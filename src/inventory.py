"""
Module 3 - Inventory Management (collections.deque as queue / stack)

Stores the units of each blood group in order of collection and removes
expired units.

Each unit is represented only by its collection day (an integer).
Units are always added to the RIGHT end of the deque, so the deque is
sorted from oldest (left) to freshest (right):

    left  [ day 3, day 5, day 5, day 9, day 12 ]  right
            oldest                       freshest

FIFO (queue behaviour): issue from the left  -> popleft()  (oldest first)
LIFO (stack behaviour): issue from the right -> pop()      (freshest first)
Expiry check: the oldest unit is always deque[0], so expired units are
removed from the left until the first unit is still usable.
"""

from collections import deque

import numpy as np

from compatibility import BLOOD_GROUPS


class BloodInventory:
    """One deque of collection days per blood group."""

    def __init__(self, shelf_life_days):
        self.shelf_life = shelf_life_days
        self.stock = {group: deque() for group in BLOOD_GROUPS}

    def fill_initial(self, units_per_group, rng):
        """Create the starting inventory with random ages between 0 and shelf_life-1 days.

        units_per_group : dict group -> number of units
        Units get negative collection days (they were collected before day 0).
        """
        for group in BLOOD_GROUPS:
            n = int(units_per_group[group])
            ages = np.sort(rng.integers(0, self.shelf_life, size=n))[::-1]  # oldest first
            for age in ages:
                self.stock[group].append(-int(age))

    def add_donations(self, day, donations_today):
        """Add today's donated units (collection day = today) to the right end."""
        for g, group in enumerate(BLOOD_GROUPS):
            for _ in range(int(donations_today[g])):
                self.stock[group].append(day)

    def remove_expired(self, day):
        """Remove units whose age (day - collection day) has reached the shelf life.

        Returns a dict group -> number of expired units (wastage).
        """
        expired = {}
        limit = day - self.shelf_life
        for group in BLOOD_GROUPS:
            q = self.stock[group]
            n = 0
            while q and q[0] <= limit:
                q.popleft()
                n += 1
            expired[group] = n
        return expired

    def available(self, group):
        """Number of units of `group` in stock."""
        return len(self.stock[group])

    def issue(self, group, policy):
        """Take one unit of `group` out of stock and return its collection day.

        policy = "FIFO" -> oldest unit (queue), "LIFO" -> freshest unit (stack)
        """
        if policy == "FIFO":
            return self.stock[group].popleft()
        if policy == "LIFO":
            return self.stock[group].pop()
        raise ValueError("policy must be 'FIFO' or 'LIFO'")

    def total_units(self):
        return sum(len(q) for q in self.stock.values())
