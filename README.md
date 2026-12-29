# ArenaX

Esports Tournament & League Management System · CSC270

## Open the database study guide

Download the repository using **Code → Download ZIP** and extract it. Open [docs/design/index.html](docs/design/index.html) in Edge, Chrome or Firefox. Each interactive HTML diagram also works by itself offline.

| Resource | What to explore |
| --- | --- |
| [Chen ERD](docs/design/ERD.html) · [full SVG](docs/design/ERD.svg) | Entries, players, teams, tournaments, competition, reviews and money |
| [Enhanced ERD](docs/design/EERD.html) · [full SVG](docs/design/EERD.svg) | Inheritance, specialization, category, aggregation and composition |
| [Entity catalog](docs/design/entity_catalog.md) | Identity, attributes and assumptions |
| [Relationship catalog](docs/design/relationship_catalog.md) | Cardinality, participation and relationship attributes |
| [EER concepts](docs/design/eer_concepts.md) | Explanations and questions for joint review |

Choose a module and use the diagram menu to switch sheets. Click an entity to inspect its attributes. Drag the canvas to pan, use **+** or **−** to zoom and **Fit** to reset. **Save SVG** exports the current diagram. **Print / PDF** prints the entire selected sheet.

## Project status

The HTML, SVG and catalogs are AI-generated study material based on the supplied [v2 specification](ArenaX_Project_Specification.md), [proposal](ArenaX_Project_Proposal.pdf) and team workflows for [Ashar](ArenaX_Ashar_Workflow.pdf) and [Zarak](ArenaX_Zarak_Workflow.pdf). The [course brief](DB_Semester_Project_Description.pdf) §8 requires students to author the assessed work independently.

The repository currently contains references, study documents and empty application folders. The first planned integration test is a four-slot TEAM event with a PKR 1,000 fee. One valid confirmation should produce a single confirmed entry and PKR 1,000 in gross receipts. Live database verification is pending.
