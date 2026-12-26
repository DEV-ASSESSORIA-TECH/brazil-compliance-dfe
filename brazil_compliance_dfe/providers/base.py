"""What every issuing provider implements."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from typing import ClassVar

AUTHORIZED = "Authorized"
REJECTED = "Rejected"
CANCELLED = "Cancelled"
NOT_FOUND = "Not Found"


class NoAnswer(Exception):
	"""Nobody knows whether the provider received the request: timeout, dropped connection, server error."""


@dataclass(frozen=True)
class Answer:
	"""Definitive answer of a provider."""

	status: str
	access_key: str | None = None
	authorized_at: datetime | None = None
	code: str | None = None
	message: str | None = None
	# As received, byte by byte. A query of a cancelled document brings both.
	xml: bytes | None = None
	cancellation_xml: bytes | None = None
	pdf: bytes | None = None


class Provider(ABC):
	"""An authorized document has its XML in every answer, and the PDF if the provider makes it.

	Each method makes one attempt and returns an `Answer`, or raises `NoAnswer`. It never repeats an
	attempt, changes the document or commits. The document row is locked during the call: a request must
	time out before the lock wait of the database, 50 seconds by default.

	The provider identifies a document by its CNPJ, series and number."""

	# Environments in which it works.
	environments: ClassVar[tuple[str, ...]] = ("Test", "Production")

	def __init__(self, settings):
		self.settings = settings

	@abstractmethod
	def issue(self, doc) -> Answer:
		"""`AUTHORIZED` or `REJECTED`."""

	@abstractmethod
	def query(self, doc) -> Answer:
		"""`AUTHORIZED`, `REJECTED`, `CANCELLED` or `NOT_FOUND`."""

	@abstractmethod
	def cancel(self, doc, reason: str) -> Answer:
		"""`CANCELLED`, or `REJECTED` when the document remains authorized."""
