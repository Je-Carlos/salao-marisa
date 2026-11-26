import logging
import re


class SanitizeFilter(logging.Filter):
    def filter(self, record):
        message = record.getMessage()
        record.msg = re.sub(
            r"(?i)(password|token|secret|cookie|authorization)([=:]\s*)\S+",
            r"\1\2[REDACTED]",
            message,
        )
        record.args = ()
        return True
