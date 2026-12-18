"""
Module 4 - Allocation Logic and Policies (Python, numpy)

Assigns available units to incoming requests according to the compatibility
rules and the selected issuing policy.

Algorithm for one request of blood group r
------------------------------------------
for donor group d in SUBSTITUTION_PRIORITY[r]:        # own group first, O- last
    if d == "O-" and r != "O-" and stock(O-) <= reserve:
        skip d                                        # O-negative reserve rule
    if stock(d) > 0:
        issue one unit of d with the policy (FIFO / LIFO)
        return the unit
record a shortage                                    # no compatible unit
"""

from compatibility import SUBSTITUTION_PRIORITY


def allocate_one(inventory, recipient, policy, o_neg_reserve=0):
    """Try to serve one patient of group `recipient`.

    Returns (donor_group, collection_day) if a unit was issued,
    or (None, None) if the request could not be met (shortage).
    """
    for donor in SUBSTITUTION_PRIORITY[recipient]:
        if donor == "O-" and recipient != "O-":
            # O-negative units are kept for O-negative patients when stock is low
            if inventory.available("O-") <= o_neg_reserve:
                continue
        if inventory.available(donor) > 0:
            collection_day = inventory.issue(donor, policy)
            return donor, collection_day
    return None, None
