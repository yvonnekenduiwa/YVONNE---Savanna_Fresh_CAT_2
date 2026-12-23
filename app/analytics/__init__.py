"""Analytics plane for the Savanna Fresh CAT 2 capstone.

A small, in-project ELT layer that builds an analytical warehouse in a
separate SQLite database from the operational cold-chain database.  The
operational database is always read through a read-only connection and a
consistent snapshot - never modified.
"""
