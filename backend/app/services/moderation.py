"""Image moderation abstraction.

Every uploaded photo is scanned before it becomes public. A scan returns a
:class:`ModerationDecision` with ``approved`` plus any labels. The gating rule
lives in the post router: a post is only flipped to ``approved`` when the scan
approves; anything else stays non-public. This guarantees a flagged image never
goes public.

The ``stub`` backend approves everything (dev). The ``rekognition`` backend would
call AWS ``DetectModerationLabels`` synchronously and, critically, route any CSAM
signal to the NCMEC reporting pathway — legally mandatory in the US and never to
be skipped.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field

from app.config import get_settings

_settings = get_settings()

# Labels that must never be public. CSAM additionally triggers NCMEC reporting.
BLOCKING_LABELS = {"explicit_nudity", "sexual_activity", "graphic_violence", "csam"}
CSAM_LABEL = "csam"


@dataclass
class ModerationDecision:
    approved: bool
    labels: list[str] = field(default_factory=list)
    requires_ncmec_report: bool = False


class ModerationBackend(ABC):
    @abstractmethod
    def scan(self, image_key: str) -> ModerationDecision:
        """Scan the stored image and return an approve/deny decision."""


class StubModeration(ModerationBackend):
    """Dev backend. Approves everything except keys containing a blocking label.

    Naming a test image ``.../csam.jpg`` lets tests exercise the reject/NCMEC
    path deterministically without any external service.
    """

    def scan(self, image_key: str) -> ModerationDecision:
        lower = image_key.lower()
        hits = [label for label in BLOCKING_LABELS if label in lower]
        if hits:
            return ModerationDecision(
                approved=False,
                labels=hits,
                requires_ncmec_report=CSAM_LABEL in hits,
            )
        return ModerationDecision(approved=True, labels=[])


class RekognitionModeration(ModerationBackend):  # pragma: no cover - needs AWS
    """Production backend calling AWS Rekognition DetectModerationLabels."""

    def scan(self, image_key: str) -> ModerationDecision:
        raise NotImplementedError("Configure AWS Rekognition to enable live moderation.")


def get_moderation() -> ModerationBackend:
    if _settings.moderation_backend == "rekognition":
        return RekognitionModeration()
    return StubModeration()


def report_to_ncmec(image_key: str, user_id: int) -> None:  # pragma: no cover
    """Placeholder for the mandatory CSAM → NCMEC reporting pathway.

    In production this files a CyberTipline report and preserves evidence per
    legal requirements. It must exist and be wired to the moderation reject path.
    """
    # Intentionally left as a documented integration point.
    return None
