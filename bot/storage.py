from datetime import UTC, datetime
from typing import Any

from models import ContextRequest, ContextResponse, StoredContext


class ContextStore:
    """
    In-memory storage for different context scopes.
    """

    def __init__(self) -> None:
        """
        Initializes the context store with empty scopes and records start time.
        """
        self.categories: dict[str, StoredContext] = {}
        self.merchants: dict[str, StoredContext] = {}
        self.customers: dict[str, StoredContext] = {}
        self.triggers: dict[str, StoredContext] = {}
        self.started_at: datetime = datetime.now(UTC)

    def _get_store(self, scope: str) -> dict[str, StoredContext]:
        """
        Retrieves the underlying dictionary for a given scope.

        Args:
            scope: The context scope ("category", "merchant", "customer", "trigger").

        Returns:
            The dictionary storing contexts for the specified scope.

        Raises:
            ValueError: If the scope is invalid.
        """
        match scope:
            case "category":
                return self.categories
            case "merchant":
                return self.merchants
            case "customer":
                return self.customers
            case "trigger":
                return self.triggers
            case _:
                raise ValueError(f"Invalid scope: {scope}")

    def store(self, context: ContextRequest) -> ContextResponse:
        """
        Stores a context request after validating its version.

        Args:
            context: The ContextRequest to store.

        Returns:
            A ContextResponse indicating success or version conflict.
        """
        store_dict = self._get_store(context.scope)
        current_time = datetime.now(UTC)

        existing = store_dict.get(context.context_id)
        if existing is not None:
            if context.version <= existing.version:
                return ContextResponse(
                    accepted=False,
                    reason="stale_version",
                    current_version=existing.version
                )

        stored = StoredContext(
            version=context.version,
            payload=context.payload,
            stored_at=current_time
        )
        store_dict[context.context_id] = stored

        return ContextResponse(
            accepted=True,
            ack_id=f"ack_{context.context_id}_v{context.version}",
            stored_at=current_time
        )

    def get(self, scope: str, context_id: str) -> dict[str, Any] | None:
        """
        Retrieves the payload of a stored context.

        Args:
            scope: The scope of the context.
            context_id: The identifier of the context.

        Returns:
            The payload dict if found, otherwise None.
        """
        context = self.get_context(scope, context_id)
        return context.payload if context is not None else None

    def get_context(self, scope: str, context_id: str) -> StoredContext | None:
        """
        Retrieves the StoredContext object.

        Args:
            scope: The scope of the context.
            context_id: The identifier of the context.

        Returns:
            The StoredContext if found, otherwise None.
        """
        store_dict = self._get_store(scope)
        return store_dict.get(context_id)

    def get_version(self, scope: str, context_id: str) -> int | None:
        """
        Retrieves the version of a stored context.

        Args:
            scope: The scope of the context.
            context_id: The identifier of the context.

        Returns:
            The version int if found, otherwise None.
        """
        context = self.get_context(scope, context_id)
        return context.version if context is not None else None

    def count(self, scope: str) -> int:
        """
        Returns the number of objects stored in the specified scope.

        Args:
            scope: The scope to count.

        Returns:
            The count of items in the scope.
        """
        store_dict = self._get_store(scope)
        return len(store_dict)

    def total_counts(self) -> dict[str, int]:
        """
        Returns the counts of objects in all scopes.

        Returns:
            A dictionary with counts of categories, merchants, customers, and triggers.
        """
        return {
            "category": self.count("category"),
            "merchant": self.count("merchant"),
            "customer": self.count("customer"),
            "trigger": self.count("trigger")
        }

    def reset(self) -> None:
        """
        Clears all stored contexts from every scope.
        """
        self.categories.clear()
        self.merchants.clear()
        self.customers.clear()
        self.triggers.clear()
