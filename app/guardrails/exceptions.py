from app.schemas.guardrails import GuardrailResult


class InputGuardrailError(ValueError):

    def __init__(self, result: GuardrailResult):
        self.result = result
        self.code = result.code
        super().__init__(result.reason)
