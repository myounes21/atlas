"""Listens for push / repository.created / repository.deleted events.
Repo discovery, indexing, reindexing, and add/remove are all event-driven
from here. The one manual step outside this is granting the App access.
"""
