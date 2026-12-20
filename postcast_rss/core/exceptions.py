class PodcastException(Exception):
    """
    Custom exception for podcast-related errors.
    """

    pass


class UpstreamPodcastError(PodcastException):
    def __init__(self, status_code: int, reason: str | None):
        super().__init__(f"Failed to fetch data from API: {status_code} {reason}")
        self.status_code = status_code
