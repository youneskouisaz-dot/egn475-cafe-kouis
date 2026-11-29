# Week 5 Assignment 2 Reflection — Draft

I used the Week 4 findings supplied for this iteration as a checklist, while
keeping the source of each claim clear. The repository's earlier AI log records
some verification work, but it does not contain raw tester notes for all five
findings, so I have not described them as independently confirmed human
feedback. I also separated behavior already addressed by earlier commits from
the work completed now.

The most useful change in this iteration was showing unavailable menu items
instead of hiding them. A customer can now see a Sold Out badge on the menu and
item detail page, while the ordering control is disabled. The cart route still
checks availability on the server, so disabling the button is not the only
protection. I added automated tests for the menu and detail-page behavior and
updated the manual-test and screenshot checklists.

The suite passed 54 tests, but these results are automated checks, not a
substitute for the manual browser checks or screenshots that remain to be
completed. The earlier commits for database-backed cart handling and checkout
and kitchen workflows provide evidence for other reported findings. Cart
removal still removes a whole line; if the intended feedback was to decrement
one unit, that remains future work. This process reminded me to distinguish
reported feedback, code observations, and verified results rather than
overstate what the evidence shows.
