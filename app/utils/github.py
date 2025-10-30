import hmac
import hashlib


def verify_github_webhook(payload: bytes, secret: str, signature_header: str | None) -> bool:
	"""Verify X-Hub-Signature-256 header with shared secret."""
	if not signature_header or not signature_header.startswith("sha256="):
		return False
	provided = signature_header.split("=", 1)[1]
	digest = hmac.new(secret.encode("utf-8"), payload, hashlib.sha256).hexdigest()
	# Use hmac.compare_digest for timing-safe compare
	return hmac.compare_digest(provided, digest)
