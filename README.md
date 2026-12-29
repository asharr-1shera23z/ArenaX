# ArenaX · CSC270

Esports Tournament & League Management System — database foundation 1.0

[Database setup](DATABASE_SETUP.md) · [Ashar](HANDOFF_ASHAR.md) · [Zarak](HANDOFF_ZARAK.md) · [Verification status](PROJECT_PROGRESS.md) · [PR notes](PULL_REQUEST.md)

Download or clone the branch and open [the design index](docs/design/index.html) locally. Each diagram includes offline controls. Start with the approved lifecycle and open the combined sheet for the implementation details.

| Area | Source |
|---|---|
| Assessment | [Course brief](DB_Semester_Project_Description.pdf), [compliance matrix](docs/requirements/compliance.md), [requirements and decisions](docs/requirements/traceability.md) |
| Original scope | [Proposal](ArenaX_Project_Proposal.pdf), [specification](ArenaX_Project_Specification.md), [Ashar workflow](ArenaX_Ashar_Workflow.pdf), [Zarak workflow](ArenaX_Zarak_Workflow.pdf) |
| Concept | [Final Chen](docs/references/ArenaX_Chen_EERD_Final.html), [handoff](docs/references/ArenaX_Codex_Handoff.md), [change log](docs/design/CHANGELOG.md) |
| Structure | [Mapping](docs/design/eer_to_relational_mapping.md), [keys](docs/design/relational_schema.md), [dictionary](docs/design/data_dictionary.md), [normalization](docs/normalization/normalization.html) |
| Reports | [Q01–60](docs/query_catalog.md), [algebra and calculus](docs/relational_algebra_calculus.md) |
| Execution | [Oracle](database/oracle/ORACLE_SETUP.md), [MongoDB](database/mongodb/MONGODB_SETUP.md), [synchronization](docs/integration/contract.md) |

Oracle is authoritative for official competition, registrations and finance. MongoDB stores observations and verified versioned projections. Ashar owns the shared Oracle schema and Q01–Q48. Zarak owns MongoDB, Q49–Q60, aggregation, migration and cross-database verification. Run the joint migration against Ashar’s existing schema and one selected MongoDB database.

The written assessment brief §8 prohibits AI-generated submissions. The team reports instructor permission for assistance. Confirm and retain the permitted scope before submitting any generated work.
