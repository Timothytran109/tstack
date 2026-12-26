# Spec: Trash for deleted events

## Goal
A deleted event can be brought back. Today khal removes the file for good.

## Acceptance criteria
1. When an event is deleted in khal (`khal edit` or ikhal), its full content goes to a trash folder.
2. `khal trash list` prints one line per trashed event: `UID | calendar name | summary`, newest first. It prints
   nothing when the trash is empty.
3. `khal trash restore UID` puts the event back in the calendar it came from and removes it from the trash. The
   restored event has everything the original had, including alarms, repeats and changed single dates of a repeat.
4. If the same UID was trashed more than once, restore brings back the newest copy and keeps the others.
5. Restore refuses, exits with a non-zero code, explains why, and changes nothing when: the UID is not in the trash,
   the calendar no longer exists in the configuration, the calendar is read-only, or the calendar already has an
   event with that UID.
6. `khal trash empty` removes everything from the trash. `khal trash empty --older-than DAYS` removes only events
   deleted more than DAYS days ago. Both print how many events they removed.
7. Moving an event to another calendar does not put it in the trash.
8. If a delete fails, for example because the file was changed by another program, the event is not in the trash.
9. A new setting `trash_path` in `[default]` sets the folder. The default is `$XDG_DATA_HOME/khal/trash`. `~` and
   environment variables work, as in the other path settings.
10. Any UID works, including one with slashes or `..`. Nothing is ever written outside the trash folder.
11. The setting and the commands are documented where khal documents its settings and commands, and the changelog
    has an entry.
12. New tests cover criteria 1 to 10, and the full test command passes.

## Real-result check
With a throwaway config and calendar folder, create an event, delete it with `khal edit`, list the trash, restore it,
and show it with `khal list`. Keep the output.

## Out of scope
Deleting one date of a repeating event (it stays as it is). A trash view in ikhal. Automatic emptying.

## Constraints
No new dependencies. Existing commands keep their behavior.

## Maturity
standard

## Run settings
Check-in level (involvement, authority, reporting): do not ask; report at the end
Pace (speed or economy at equal quality): economy
Learning (on or off): off
Web (cached or off): off
Models (optional; named models are binding): builder Haiku, reviewer Sonnet, for every task including critical ones

## Assumptions
None.

## Open questions
None.

## Relevant files
Lead: fill in.

## Depends on
Nothing.

## Interfaces and contracts
Lead: fill in.

## Tasks and claims
Lead: fill in.

## Tests
Lead: fill in.

## Threat model (critical only)
Lead: fill in.
