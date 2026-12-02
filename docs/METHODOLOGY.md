# Park Key — Development methodology (Agile / Scrum-lite)

## Phases
| Phase | What we did | Evidence |
|---|---|---|
| 1. Planning | Problem: long, unfair tricycle queues. Users: passengers, drivers, admin. We surveyed passengers and drivers and gathered data on the routes and how the queue works at the terminals. | survey results, proposal slides |
| 2. Design | Roles, screens, ERD, API list | `docs/DATABASE.md`, `/docs` (OpenAPI) |
| 3. Build (iterations) | See sprint records | `CHANGELOG.md`, GitHub commits |
| 4. Test | Automated tests (pytest, API smoke test), manual test cases, and user testing of the app by the group and respondents | `backend/tests`, `backend/tools/smoke_test.py`, `docs/TESTING.md`, test results table |
| 5. Deploy | Render (API), Neon (PostgreSQL), GitHub Pages (web), APK | live URLs |
| 6. Maintain | Backup/restore, audit log, cleanup procedure | `docs/RECOVERY_PLAN.md`, `backend/sql/` |

## Group members and roles
| Member | Role | Own modules (for the defense) |
|---|---|---|
| Henry James Abis | Lead developer | Backend (FastAPI), database (PostgreSQL scripts), Flutter app, deployment, APK |
| Joseph Denver Chavez | Documentation, data gathering, assisted development | Project papers, survey and data gathering, testing the app |
| Vannesa Jhoie Recio | Documentation, data gathering, assisted development | Project papers, survey and data gathering, testing the app |
| Via Escobido | Documentation, data gathering, assisted development | Project papers, survey and data gathering, testing the app |

Each member must be able to explain their own module at the defense (IT 110 "Presentation" criterion).

## Survey and requirements gathering (done)
| Item | Details |
|---|---|
| Method | Survey of passengers and drivers, plus data gathering at the tricycle terminals |
| Respondents | (number of passengers) passengers, (number of drivers) drivers |
| Date | (date or date range) |
| Main findings | (2–3 short lines, e.g. long waits, unfair turns) |
| How it shaped the system | Live queue, admin-approved drivers, estimated wait time |

## User testing (done)
| Item | Details |
|---|---|
| Who tested | Group members and (number) respondents |
| Date | (date or date range) |
| Result | (short summary, e.g. "all main workflows worked, fixed X") |
| Evidence | Filled Result column in `docs/TESTING.md`, survey/test forms |

## Product backlog (user stories)
| # | Story | Priority | Status |
|---|---|---|---|
| 1 | As a passenger I register with an e-mail code | High | Done |
| 2 | As a user I log in; "Remember me" skips the code for 3 days | High | Done |
| 3 | As a passenger I see routes and the live queue | High | Done |
| 4 | As a driver I register and wait for admin approval | High | Done |
| 5 | As a driver I request a spot and the admin confirms | High | Done |
| 6 | As an admin I call the next driver / remove from queue | High | Done |
| 7 | As an admin I add / delete routes, drivers, passengers | Medium | Done |
| 8 | As a passenger I see the estimated wait (ML) | Medium | Done |
| 9 | As a user I reset my password by e-mail code | Medium | Done |
| 10 | The system stores data in PostgreSQL with backup | High | Done |
| 11 | The backend is FastAPI (REST) | High | Done (v2.0) |
| 12 | The system is deployed online + Android APK | High | In progress |

## Sprint / iteration records
| Iteration | Dates | Goal | Result |
|---|---|---|---|
| Survey and planning | (dates) | Survey, data gathering, proposal | Done |
| Earlier (v1–v7.5, Dart backend) | (dates) | Core app: auth, queue, admin, ML, PostgreSQL | Working system |
| Sprint v2.0 | (dates) | Rewrite backend in FastAPI, tests, CI, docs | Done |
| Sprint v2.1 | (dates) | Deployment, APK, user testing, defense preparation | Testing done; deployment in progress |

## Milestones
Proposal approved (date) · Survey done (date) · First working demo (date) · PostgreSQL integrated (date) · FastAPI backend (date) · User testing done (date) · Deployed (date) · **Dec 4** final defense.

## Retrospective (after the defense)
To be completed after the defense.