class AutopilotError(Exception):
    pass


class SafetyError(AutopilotError):
    pass


class ProviderError(AutopilotError):
    pass


class MediaError(AutopilotError):
    pass


class QAError(AutopilotError):
    pass
