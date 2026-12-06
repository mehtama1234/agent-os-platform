# ADR-108: Document live response codes in the hosted route contract

- Status: Accepted
- Date: 2026-12-06

## Context

The hosted route matrix compared live and checked-in operation paths, route
classifications, held responses, and cache controls. It did not compare live
response codes with the contract. Both staging and production audits reported
95/95 operation parity with no findings even though 81 live response codes
across 18 operations were absent from the checked-in contract.

## Decision

Every response code declared by the live OpenAPI operation must also be
documented by the checked-in contract. Contract-only response codes remain
allowed because security and framework behavior can be represented more
generally by the contract than by the route declaration.

The checked-in contract now includes the missing live responses, including
validation errors and the TITO gateway's no-store HTTP error statuses. The
hosted route matrix reports any future live response code omitted from the
contract. This check does not relax held routes or establish runtime behavior
in a hosted account.

## Consequences

Staging and production route audits now verify response-code coverage in
addition to operation coverage and hosted gate declarations. Changes to
framework or provider error behavior must update the contract alongside the
live API. These are OpenAPI consistency checks, not live deployment evidence.
