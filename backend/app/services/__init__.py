"""Pluggable service layer (storage, moderation, email) and pure domain logic.

The ``*_backend`` settings pick a concrete implementation at runtime so the app
runs locally with zero external accounts while production swaps in S3/R2,
Rekognition, and a real email provider without touching call sites.
"""
