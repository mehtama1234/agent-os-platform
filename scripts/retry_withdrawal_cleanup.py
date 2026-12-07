"""Inspect or retry a tenant's idempotent local withdrawal cleanup."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode, urlsplit, urlunsplit
from urllib.request import Request, urlopen


ROOT = Path(__file__).resolve().parents[1]
GRANT_ID = re.compile(r"^[a-f0-9]{32}$")
MAX_RESPONSE_BYTES = 1024 * 1024
HISTORY_PAGE_SIZE = 20
MAX_HISTORY_PAGES = 1000
MAX_HISTORY_ATTEMPTS = HISTORY_PAGE_SIZE * MAX_HISTORY_PAGES
CLEANUP_STATUSES = {
    "complete", "review_required", "failed", "interrupted", "integrity_invalid"
}


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("JSON object contains duplicate keys")
        result[key] = value
    return result


def _reject_constant(value: str):
    raise ValueError(f"JSON constant {value} is unsupported")


def _base_url(value: str) -> str:
    parsed = urlsplit(value)
    local_http = parsed.scheme == "http" and parsed.hostname in {
        "localhost", "127.0.0.1", "::1"
    }
    if (
        parsed.scheme != "https" and not local_http
        or not parsed.hostname
        or parsed.username is not None
        or parsed.password is not None
        or parsed.query
        or parsed.fragment
    ):
        raise ValueError("base URL must use HTTPS (HTTP is allowed only for loopback)")
    return urlunsplit((parsed.scheme, parsed.netloc, parsed.path.rstrip("/"), "", ""))


def _request(
    base_url: str,
    token: str,
    method: str,
    path: str,
    body=None,
    *,
    include_headers: bool = False,
):
    payload = None if body is None else json.dumps(body, separators=(",", ":")).encode()
    request = Request(
        base_url + path,
        data=payload,
        method=method,
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/json",
            "Cache-Control": "no-store",
            **({"Content-Type": "application/json"} if payload is not None else {}),
        },
    )
    try:
        with urlopen(request, timeout=30) as response:
            payload = response.read(MAX_RESPONSE_BYTES + 1)
            if len(payload) > MAX_RESPONSE_BYTES:
                raise RuntimeError("cleanup API response exceeded the size limit")
            try:
                value = json.loads(
                    payload,
                    object_pairs_hook=_unique_object,
                    parse_constant=_reject_constant,
                )
            except (UnicodeDecodeError, json.JSONDecodeError, RecursionError, ValueError):
                raise RuntimeError(
                    "cleanup API response was unavailable or malformed"
                ) from None
            headers = {key.lower(): value for key, value in response.headers.items()}
            if include_headers:
                return response.status, value, headers
            return response.status, value
    except HTTPError as exc:
        raise RuntimeError(f"cleanup API returned HTTP {exc.code}") from None
    except URLError as exc:
        raise RuntimeError("cleanup API request failed") from None
    except (TimeoutError, OSError):
        raise RuntimeError("cleanup API response was unavailable or malformed") from None


def _reserve_report(path: Path) -> tuple[Path, int]:
    target = path.expanduser().resolve()
    if target == ROOT or ROOT in target.parents:
        raise ValueError("report path must be outside the repository")
    descriptor = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    os.fchmod(descriptor, 0o600)
    return target, descriptor


def _write_report(path: Path, report: dict) -> str:
    target, descriptor = _reserve_report(path)
    digest = hashlib.sha256(
        json.dumps(report, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    envelope = {"report": report, "report_sha256": digest}
    with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
        json.dump(envelope, stream, sort_keys=True, separators=(",", ":"))
        stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())
    os.chmod(target, stat.S_IRUSR | stat.S_IWUSR)
    return digest


def _read_cleanup_history(
    base_url: str,
    token: str,
    resource: str,
    target_type: str,
    target_id: str,
) -> tuple[list[dict], int, int, str]:
    attempts: list[dict] = []
    seen_ids: set[str] = set()
    seen_cursors: set[str] = set()
    cursor = None
    snapshot_count = None
    purged_count = None
    purged_ids_sha256 = None
    pages = 0
    while True:
        pages += 1
        if pages > MAX_HISTORY_PAGES:
            raise RuntimeError("cleanup API history exceeded the page limit")
        query = {"limit": HISTORY_PAGE_SIZE}
        if cursor is not None:
            query["cursor"] = cursor
        status, history = _request(
            base_url, token, "GET", resource + "/cleanup-attempts?" + urlencode(query)
        )
        if (
            status != 200
            or not isinstance(history, dict)
            or not isinstance(history.get("attempts"), list)
            or not isinstance(history.get("history_truncated"), bool)
            or not isinstance(history.get("snapshot_count"), int)
            or isinstance(history.get("snapshot_count"), bool)
            or not 0 <= history["snapshot_count"] <= MAX_HISTORY_ATTEMPTS
            or type(history.get("purged_attempt_count")) is not int
            or not 0 <= history["purged_attempt_count"] <= MAX_HISTORY_ATTEMPTS
            or not isinstance(history.get("purged_attempt_ids_sha256"), str)
            or re.fullmatch(r"[a-f0-9]{64}", history["purged_attempt_ids_sha256"]) is None
        ):
            raise RuntimeError("cleanup API returned an invalid attempt history")
        if snapshot_count is None:
            snapshot_count = history["snapshot_count"]
        elif history["snapshot_count"] != snapshot_count:
            raise RuntimeError("cleanup API history snapshot changed during pagination")
        if purged_count is None:
            purged_count = history["purged_attempt_count"]
            purged_ids_sha256 = history["purged_attempt_ids_sha256"]
        elif history["purged_attempt_count"] != purged_count or history["purged_attempt_ids_sha256"] != purged_ids_sha256:
            raise RuntimeError("cleanup API purged-history snapshot changed during pagination")
        page_attempts = history["attempts"]
        if len(page_attempts) > HISTORY_PAGE_SIZE:
            raise RuntimeError("cleanup API returned an oversized history page")
        for attempt in page_attempts:
            if (
                not isinstance(attempt, dict)
                or attempt.get("target_type") != target_type
                or attempt.get("target_id") != target_id
                or not isinstance(attempt.get("attempt_id"), str)
                or re.fullmatch(r"[a-f0-9]{32}", attempt["attempt_id"]) is None
                or attempt["attempt_id"] in seen_ids
                or not isinstance(attempt.get("status"), str)
                or attempt["status"] not in CLEANUP_STATUSES
            ):
                raise RuntimeError("cleanup API returned an invalid attempt history")
            seen_ids.add(attempt["attempt_id"])
            attempts.append(attempt)
        next_cursor = history.get("next_cursor")
        if history["history_truncated"] != (next_cursor is not None):
            raise RuntimeError("cleanup API returned an invalid history cursor")
        if next_cursor is None:
            break
        if (
            not isinstance(next_cursor, str)
            or not next_cursor
            or len(next_cursor) > 2048
            or next_cursor in seen_cursors
        ):
            raise RuntimeError("cleanup API returned an invalid history cursor")
        seen_cursors.add(next_cursor)
        cursor = next_cursor
    if snapshot_count is None or len(attempts) != snapshot_count:
        raise RuntimeError("cleanup API history did not match its snapshot count")
    return attempts, pages, purged_count, purged_ids_sha256


def _action_attempt(action_status: int, result: object, headers: dict, target_type: str) -> dict:
    if type(action_status) is not int or action_status not in {200, 202}:
        raise RuntimeError("cleanup retry action returned an invalid status")
    if target_type == "purpose_grant":
        if not isinstance(headers, dict):
            raise RuntimeError("cleanup retry action omitted its response headers")
        attempt_id = headers.get("x-withdrawal-cleanup-attempt-id")
        result_sha256 = headers.get("x-withdrawal-cleanup-result-sha256")
        attempt_status = None
    else:
        cleanup_attempt = result.get("cleanup_attempt") if isinstance(result, dict) else None
        if not isinstance(cleanup_attempt, dict):
            raise RuntimeError("cleanup retry action omitted its attempt evidence")
        attempt_id = cleanup_attempt.get("attempt_id")
        result_sha256 = cleanup_attempt.get("result_sha256")
        attempt_status = cleanup_attempt.get("status")
    if (
        not isinstance(attempt_id, str)
        or re.fullmatch(r"[a-f0-9]{32}", attempt_id) is None
        or not isinstance(result_sha256, str)
        or re.fullmatch(r"[a-f0-9]{64}", result_sha256) is None
        or (
            attempt_status is not None
            and (
                not isinstance(attempt_status, str)
                or attempt_status not in CLEANUP_STATUSES
            )
        )
    ):
        raise RuntimeError("cleanup retry action omitted valid attempt evidence")
    return {
        "attempt_id": attempt_id,
        "result_sha256": result_sha256,
        "status": attempt_status,
    }


def run(args) -> dict:
    base_url = _base_url(args.base_url)
    token = os.environ.get("AGENT_CLEANUP_RETRY_TOKEN", "")
    if not token or "\n" in token or "\r" in token:
        raise ValueError("AGENT_CLEANUP_RETRY_TOKEN must contain the owner bearer token")
    if args.target_type == "purpose_grant" and not GRANT_ID.fullmatch(args.target_id):
        raise ValueError("purpose-grant target ID must be 32 lowercase hexadecimal characters")
    if not args.target_id or len(args.target_id) > 256:
        raise ValueError("target ID must contain 1 to 256 characters")

    encoded_id = quote(args.target_id, safe="")
    if args.target_type == "purpose_grant":
        resource = f"/v1/consents/grants/{encoded_id}"
    else:
        resource = f"/v1/source-families/{encoded_id}"
    action_status = None
    action_attempt = None
    if args.mode == "apply":
        action_path = resource + ("/withdraw" if args.target_type == "purpose_grant" else "/withdraw")
        action_status, action_result, action_headers = _request(
            base_url,
            token,
            "POST",
            action_path,
            {"reason": "owner_requested_cleanup_retry"},
            include_headers=True,
        )
        action_attempt = _action_attempt(
            action_status, action_result, action_headers, args.target_type
        )
    attempts, history_pages, purged_attempt_count, purged_attempt_ids_sha256 = _read_cleanup_history(
        base_url, token, resource, args.target_type, args.target_id
    )
    action_attempt_status = None
    if action_attempt is not None:
        matching_attempts = [
            attempt for attempt in attempts
            if attempt["attempt_id"] == action_attempt["attempt_id"]
            and attempt["result_sha256"] == action_attempt["result_sha256"]
        ]
        if len(matching_attempts) != 1:
            raise RuntimeError("cleanup history did not contain the applied retry attempt")
        action_attempt_status = matching_attempts[0]["status"]
    history_status = 200
    report = {
        "version": 1,
        "mode": args.mode,
        "target_type": args.target_type,
        "target_id": args.target_id,
        "captured_at": datetime.now(timezone.utc).isoformat(),
        "action_http_status": action_status,
        "action_attempt_id": action_attempt["attempt_id"] if action_attempt else None,
        "action_result_sha256": action_attempt["result_sha256"] if action_attempt else None,
        "action_attempt_status": action_attempt_status,
        "history_http_status": history_status,
        "history_truncated": False,
        "history_page_count": history_pages,
        "snapshot_attempt_count": len(attempts),
        "purged_attempt_count": purged_attempt_count,
        "purged_attempt_ids_sha256": purged_attempt_ids_sha256,
        "attempts": attempts,
    }
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", required=True)
    parser.add_argument("--target-type", choices=("purpose_grant", "source_family"), required=True)
    parser.add_argument("--target-id", required=True)
    parser.add_argument("--mode", choices=("dry-run", "apply"), default="dry-run")
    parser.add_argument("--report-out", type=Path)
    args = parser.parse_args(argv)
    try:
        report = run(args)
        digest = _write_report(args.report_out, report) if args.report_out else hashlib.sha256(
            json.dumps(report, sort_keys=True, separators=(",", ":")).encode("utf-8")
        ).hexdigest()
    except (ValueError, RuntimeError, OSError) as exc:
        print(f"withdrawal_cleanup_status=error reason={exc}", file=sys.stderr)
        return 2
    statuses = [item["status"] for item in report["attempts"]]
    if report["history_truncated"]:
        status = "review_required"
    elif not statuses and report["purged_attempt_count"] == 0:
        status = "no_attempts"
    elif all(
        item == "complete" for item in statuses
    ):
        status = "complete"
    else:
        status = "review_required"
    print(
        f"mode={report['mode']} status={status} attempts={len(statuses)} purged={report['purged_attempt_count']} "
        f"report_sha256={digest}"
    )
    return 0 if status in {"complete", "no_attempts"} else 1


if __name__ == "__main__":
    raise SystemExit(main())
