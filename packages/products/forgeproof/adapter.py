from packages.products.base import ProductAdapter, Question, ToolSpec


class ForgeProof(ProductAdapter):
    fixture_name = "forgeproof_buggy_repo.json"
    action = ToolSpec(
        name="repair_default",
        risk="scoped edit",
        description="Preserve explicit retry counts",
    )
    question = Question(
        id="scope",
        prompt="Which behavior should the patch preserve?",
        recommended="Preserve zero retries and keep the default for None.",
    )

    def prepare(self, fixture):
        original = fixture["buggy_file"]["content"]
        return {
            "candidate": original.replace(
                "return value or 3", "return 3 if value is None else value"
            )
        }

    def rollout_choices(self, artifacts):
        original = self.fixture()["buggy_file"]["content"]
        return [
            (text, {"candidate": text}) for text in (artifacts["candidate"], original)
        ]
