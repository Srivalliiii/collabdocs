# CollabDocs — Revised Two-Member Development Plan

Since your teammate is less experienced, we should distribute the work based on **technical complexity rather than the number of models or APIs**.

Your teammate should handle easy-to-moderate tasks involving Django models, serializers, CRUD APIs, validations and basic ORM queries. You should take ownership of system architecture, authentication, RBAC, database transactions, concurrency, signals and integration.

This allows your teammate to contribute independently without introducing architectural or data integrity problems.

## 1. Revised responsibility distribution

| Module                               | Owner    | Difficulty |
| ------------------------------------ | -------- | ---------- |
| Django project initialization        | You      | Easy       |
| PostgreSQL configuration             | You      | Easy       |
| User model and authentication        | You      | Moderate   |
| Workspace model                      | Teammate | Easy       |
| WorkspaceMember model                | You      | Moderate   |
| Role-Based Access Control            | You      | Hard       |
| Workspace APIs                       | Teammate | Moderate   |
| Membership APIs                      | You      | Moderate   |
| Document model                       | You      | Moderate   |
| Document APIs                        | You      | Hard       |
| DocumentVersion model                | You      | Moderate   |
| Document versioning and transactions | You      | Hard       |
| Comment model                        | Teammate | Easy       |
| Comments and replies APIs            | Teammate | Moderate   |
| Tag model                            | Teammate | Easy       |
| Tag APIs                             | Teammate | Moderate   |
| AuditLog model                       | You      | Moderate   |
| Audit signals                        | You      | Hard       |
| Audit log retrieval API              | Teammate | Moderate   |
| Request logging middleware           | Teammate | Moderate   |
| Workspace summary and aggregation    | Teammate | Moderate   |
| Document statistics                  | You      | Moderate   |
| Document search and filtering        | You      | Moderate   |
| Query optimization                   | Both     | Moderate   |
| Postman collection                   | Teammate | Easy       |
| README documentation                 | Teammate | Easy       |
| Final integration                    | You      | Hard       |

### Workload distribution

Proposed engineering workload

Distribution weighted by technical complexity, not the number of tasks.

Member	Percentage
You — Senior responsibilities	65
Teammate — Easy to moderate responsibilities	35

| Parameter | You | Teammate |
|---|---|---|
| Difficulty | Moderate to Hard | Easy to Moderate |
| Estimated effort | 16–21 hours | 9–13 hours |
| Architectural responsibility | Primary | Limited |
| Decision-making responsibility | High | Low |
| Integration responsibility | Primary | Supporting |

These are planning estimates, not measured development times.

---

# 2. Member 1 — Your Development Plan

**Role:** Backend Lead & Core Systems Engineer

Your primary responsibility is ensuring that the system architecture, security and database consistency are correct.

## Phase 1 — Project foundation

**Branch:** `setup/foundation`

| Sequence | Task |
|---:|---|
| 1 | Initialize Git repository |
| 2 | Initialize Django using uv |
| 3 | Install dependencies |
| 4 | Configure PostgreSQL |
| 5 | Create Django applications |
| 6 | Configure environment variables |
| 7 | Configure Django REST Framework |
| 8 | Create shared folder structure |
| 9 | Configure `.gitignore` |
| 10 | Prepare `.env.example` |
| 11 | Verify database connectivity |
| 12 | Merge foundation into `main` |

Once completed, your teammate can clone the repository and begin development.

## Phase 2 — Core database foundation

**Branch:** `feature/core-schema`

| Sequence | Task                                        |
| -------: | ------------------------------------------- |
|        1 | Implement User model                        |
|        2 | Define authentication configuration         |
|        3 | Review teammate's Workspace model           |
|        4 | Implement WorkspaceMember model             |
|        5 | Define Admin, Editor and Viewer roles       |
|        6 | Implement membership uniqueness constraints |
|        7 | Implement Document model                    |
|        8 | Implement DocumentVersion model             |
|        9 | Implement AuditLog model                    |
|       10 | Configure database relationships            |
|       11 | Create migrations                           |
|       12 | Verify database schema                      |

Merge the User model and WorkspaceMember dependencies incrementally rather than waiting for the entire phase to finish.

### First handoff — User and AuditLog schema

- Start from the current integration branch, `develop`. This checkout uses root-level Django apps. Run `uv sync --locked`, `uv run python manage.py check`, and `uv run python manage.py migrate` against your local database. Use a fresh database if the old built-in Django User migrations were already applied.
- The shared user model is `users.User`. Reference it with `settings.AUTH_USER_MODEL` in foreign keys. The next teammate PR is `feature/workspace-schema`, with a UUID Workspace, an owner foreign key using `CASCADE`, a name, an active flag, and a creation timestamp. Review it before adding the membership and document migrations.
- `POST /api/users/` takes `first_name`, `last_name`, `email`, `phone`, and `password`. Use email and password as Basic Auth credentials in local Postman. Use HTTPS when sending Basic Auth credentials over a network. `GET /api/users/{id}/` is available to the account owner and Django staff. Use the authenticated `request.user` as the acting identity.
- `audit_logs.AuditLog` stores the actor, action, model name, object ID, and timestamp. The retrieval endpoint also needs an agreed access policy and document-to-workspace scope. The schema is available now so the teammate can prepare the serializer and filter contract.
- After Workspace merges, deliver WorkspaceMember, Document, the shared role permissions, and the atomic workspace creation service. Those are the next handoffs for the teammate’s Workspace, Comment, and Tag endpoints.

## Phase 3 — Authentication and RBAC

**Branch:** `feature/auth-rbac`

| Sequence | Task |
|---:|---|
| 1 | Configure DRF authentication |
| 2 | Implement User APIs |
| 3 | Implement shared workspace membership lookup |
| 4 | Implement role-checking helper functions |
| 5 | Implement reusable DRF permission classes |
| 6 | Implement workspace-scoped QuerySet filtering |
| 7 | Implement authentication tests |
| 8 | Implement role-based permission tests |
| 9 | Document permission interfaces for teammate |

Provide your teammate with ready-to-use permission classes.

```python
permission_classes = [
    IsAuthenticated,
    IsWorkspaceMember,
]
```

Your teammate should understand how to apply the permissions, but should not need to design the entire authorization mechanism.

## Phase 4 — Membership management

**Branch:** `feature/membership`

| Sequence | Task |
|---:|---|
| 1 | Create membership serializers |
| 2 | Implement member creation API |
| 3 | Implement member listing API |
| 4 | Validate role assignment |
| 5 | Prevent duplicate memberships |
| 6 | Restrict administrative operations |
| 7 | Test membership APIs |

## Phase 5 — Document lifecycle

**Branch:** `feature/document-lifecycle`

| Sequence | Task |
|---:|---|
| 1 | Implement Document serializers |
| 2 | Implement Document creation API |
| 3 | Automatically create the initial version |
| 4 | Implement Document update API |
| 5 | Implement version number generation |
| 6 | Implement `transaction.atomic()` |
| 7 | Implement `select_for_update()` |
| 8 | Implement version history API |
| 9 | Handle transaction rollback |
| 10 | Integrate document permissions |
| 11 | Test concurrent document updates |

This is the most technically complex part of the project.

## Phase 6 — Audit logging

**Branch:** `feature/audit-signals`

| Sequence | Task |
|---:|---|
| 1 | Define audit event types |
| 2 | Implement Django signals |
| 3 | Capture document creation events |
| 4 | Capture document update events |
| 5 | Capture the appropriate actor |
| 6 | Ensure transaction consistency |
| 7 | Prevent duplicate audit records |
| 8 | Test audit event creation |
| 9 | Hand over AuditLog retrieval requirements to teammate |

Your teammate will implement the API for retrieving these records, not the mechanism responsible for generating them.

## Phase 7 — Advanced queries and optimization

**Branch:** `feature/document-queries`

| Sequence | Task |
|---:|---|
| 1 | Implement document listing |
| 2 | Implement document filtering |
| 3 | Implement document search |
| 4 | Implement document statistics |
| 5 | Implement ORM aggregation |
| 6 | Apply `select_related()` |
| 7 | Apply `prefetch_related()` |
| 8 | Verify database indexes |
| 9 | Test query counts |
| 10 | Verify cross-workspace data isolation |

## Phase 8 — Final integration

**Branch:** `integration/final`

| Sequence | Task |
|---:|---|
| 1 | Review teammate's pull requests |
| 2 | Verify all model relationships |
| 3 | Verify migration consistency |
| 4 | Verify RBAC across all APIs |
| 5 | Test transaction rollback |
| 6 | Execute complete test suite |
| 7 | Test all 17 required APIs |
| 8 | Review Airtribe evaluation criteria |
| 9 | Fix critical issues |
| 10 | Merge final implementation |

---

# 3. Member 2 — Teammate Development Plan

**Role:** Backend Application Developer

**Difficulty:** Easy to Moderate

Your teammate will work primarily with standard Django and DRF functionality.

## Phase 1 — Local environment setup

**Branch:** None — use `main`.

| Sequence | Task | Difficulty |
|---:|---|---|
| 1 | Clone GitHub repository | Easy |
| 2 | Install uv | Easy |
| 3 | Execute `uv sync --locked` | Easy |
| 4 | Configure local PostgreSQL | Easy |
| 5 | Create local `.env` file | Easy |
| 6 | Verify Django configuration | Easy |
| 7 | Start development server | Easy |

```bash
git clone <repository-url>
cd CollabDocs

uv sync --locked
uv run python manage.py check
```

Run migrations once the initial User model configuration and migrations are merged.

## Phase 2 — Workspace model

**Branch:** `feature/workspace-schema`

| Sequence | Task                                              | Difficulty |
| -------: | ------------------------------------------------- | ---------- |
|        1 | Understand Workspace requirements                 | Easy       |
|        2 | Implement Workspace model                         | Easy       |
|        3 | Add required fields                               | Easy       |
|        4 | Configure field validations                       | Easy       |
|        5 | Configure Django Admin                            | Easy       |
|        6 | Generate migration after User schema is available | Easy       |
|        7 | Test Workspace creation                           | Easy       |
|        8 | Create pull request                               | Easy       |

You should review this model immediately because the Document and WorkspaceMember models depend on it.

## Phase 3 — Workspace APIs

**Branch:** `feature/workspace-api`

| Sequence | Task | Difficulty |
|---:|---|---|
| 1 | Create Workspace serializer | Easy |
| 2 | Implement Workspace creation endpoint | Moderate |
| 3 | Integrate your atomic workspace-creation service | Easy |
| 4 | Implement Workspace retrieval endpoint | Easy |
| 5 | Apply shared permission classes | Easy |
| 6 | Validate API request data | Easy |
| 7 | Test using Postman | Easy |
| 8 | Write basic API tests | Moderate |
| 9 | Create pull request | Easy |

Your teammate should not independently implement the logic that creates a workspace and its initial administrator membership in one transaction. You should provide that service.

## Phase 4 — Comment management

**Branch:** `feature/comments`

| Sequence | Task | Difficulty |
|---:|---|---|
| 1 | Understand Document model | Easy |
| 2 | Create Comment model | Easy |
| 3 | Configure foreign key relationships | Moderate |
| 4 | Configure self-referencing parent comment | Moderate |
| 5 | Create migrations | Easy |
| 6 | Create Comment serializer | Easy |
| 7 | Implement comment creation API | Moderate |
| 8 | Implement comment listing API | Easy |
| 9 | Implement threaded replies | Moderate |
| 10 | Validate parent comment belongs to the same document | Moderate |
| 11 | Apply shared permission classes | Easy |
| 12 | Test using Postman | Easy |
| 13 | Create pull request | Easy |

**Dependency:** Your Document model and shared RBAC implementation.

## Phase 5 — Tag management

**Branch:** `feature/tags`

| Sequence | Task | Difficulty |
|---:|---|---|
| 1 | Implement Tag model | Easy |
| 2 | Configure required model relationships | Moderate |
| 3 | Add uniqueness constraints | Easy |
| 4 | Create Tag serializer | Easy |
| 5 | Implement Tag creation API | Easy |
| 6 | Implement Tag attachment API | Moderate |
| 7 | Validate duplicate tags | Easy |
| 8 | Apply permission classes and workspace scoping | Moderate |
| 9 | Test APIs | Easy |
| 10 | Create pull request | Easy |

Agree on the Tag–Document relationship before generating the migrations, so both developers do not modify `documents/models.py` simultaneously.

## Phase 6 — Audit log retrieval

**Branch:** `feature/audit-api`

| Sequence | Task | Difficulty |
|---:|---|---|
| 1 | Understand existing AuditLog model | Easy |
| 2 | Create AuditLog serializer | Easy |
| 3 | Implement GET API | Easy |
| 4 | Implement required filtering | Moderate |
| 5 | Apply shared admin permission | Easy |
| 6 | Apply workspace-scoped filtering | Moderate |
| 7 | Test using Postman | Easy |
| 8 | Create pull request | Easy |

## Phase 7 — Request logging middleware

**Branch:** `feature/request-logging`

| Sequence | Task | Difficulty |
|---:|---|---|
| 1 | Understand Django middleware | Easy |
| 2 | Create middleware class | Moderate |
| 3 | Capture HTTP method | Easy |
| 4 | Capture request path | Easy |
| 5 | Capture response status | Easy |
| 6 | Calculate request execution time | Moderate |
| 7 | Configure Python logging | Moderate |
| 8 | Test middleware output | Easy |
| 9 | Create pull request | Easy |

Do not log passwords, authentication tokens or sensitive request bodies.

## Phase 8 — Workspace summary

**Branch:** `feature/workspace-summary`

| Sequence | Task | Difficulty |
|---:|---|---|
| 1 | Understand workspace relationships | Easy |
| 2 | Learn Django `Count()` | Easy |
| 3 | Implement required member aggregation | Moderate |
| 4 | Implement required document aggregation | Moderate |
| 5 | Implement remaining required summary fields | Moderate |
| 6 | Prevent duplicate counts caused by joins | Moderate |
| 7 | Create response serializer | Easy |
| 8 | Implement summary endpoint | Moderate |
| 9 | Apply permissions | Easy |
| 10 | Test summary results | Moderate |

You should review the aggregation queries before merging.

## Phase 9 — Documentation and testing

**Branch:** `docs/submission`

| Sequence | Task | Difficulty |
|---:|---|---|
| 1 | Prepare Postman collection | Easy |
| 2 | Add request examples | Easy |
| 3 | Add authentication configuration | Easy |
| 4 | Verify successful API responses | Easy |
| 5 | Verify invalid request responses | Easy |
| 6 | Verify role-based access restrictions | Moderate |
| 7 | Write README | Easy |
| 8 | Document installation instructions | Easy |
| 9 | Document environment variables | Easy |
| 10 | Prepare demo data | Easy |
| 11 | Prepare submission checklist | Easy |

---

# 4. API ownership

Based on our previously established 17 API operations:

| Method | Endpoint | Owner |
|---|---|---|
| POST | `/api/users/` | You |
| GET | `/api/users/{id}/` | You |
| POST | `/api/workspaces/` | Teammate |
| GET | `/api/workspaces/{id}/` | Teammate |
| POST | `/api/workspaces/{id}/members/` | You |
| GET | `/api/workspaces/{id}/members/` | You |
| GET | `/api/workspaces/{id}/summary/` | Teammate |
| POST | `/api/documents/` | You |
| PUT | `/api/documents/{id}/` | You |
| GET | `/api/documents/` | You |
| GET | `/api/documents/{id}/versions/` | You |
| GET | `/api/documents/{id}/stats/` | You |
| POST | `/api/comments/` | Teammate |
| GET | `/api/comments/?document={id}` | Teammate |
| POST | `/api/tags/` | Teammate |
| POST | `/api/documents/{id}/tags/` | Teammate |
| GET | `/api/audit-logs/` | Teammate |
| **Total** | **17** | **You: 9 / Teammate: 8** |

Your teammate still owns eight APIs, but these are generally less complex than your nine APIs.

# 5. Git branching architecture

Keep `main` as the stable branch. Both developers create separate feature branches.

```text
main
│
│   YOUR BRANCHES
├── setup/foundation
├── feature/core-schema
├── feature/auth-rbac
├── feature/membership
├── feature/document-lifecycle
├── feature/audit-signals
├── feature/document-queries
│
│   TEAMMATE'S BRANCHES
├── feature/workspace-schema
├── feature/workspace-api
├── feature/comments
├── feature/tags
├── feature/audit-api
├── feature/request-logging
├── feature/workspace-summary
├── docs/submission
│
│   FINAL INTEGRATION
└── integration/final
```

## Git merge sequence

| Order | Your work | Teammate's work |
|---:|---|---|
| 1 | Project foundation | Review requirements |
| 2 | User model | Workspace model |
| 3 | Membership and Document models | Middleware |
| 4 | Authentication and RBAC | Tag model |
| 5 | Membership and workspace creation service | Workspace APIs |
| 6 | Document lifecycle | Comments APIs |
| 7 | Audit signals | Tag APIs |
| 8 | Document search and statistics | Audit retrieval API |
| 9 | Transaction and concurrency tests | Workspace summary |
| 10 | Integration and security testing | Postman and documentation |
| 11 | Final merge | Final verification |

Merge prerequisite branches as soon as they are reviewed. Independent work can proceed in parallel.

## Git workflow for your teammate

Give your teammate this same workflow for every feature.

**Step 1 — Update local repository**

```bash
git switch main
git pull --ff-only origin main
```

**Step 2 — Create a feature branch**

```bash
git switch -c feature/comments
```

**Step 3 — Complete the assigned task**

Write models, serializers, APIs and tests.

**Step 4 — Verify changes**

```bash
uv run python manage.py check

uv run python manage.py makemigrations --check --dry-run

uv run python manage.py test
```

**Step 5 — Commit**

```bash
git add comments/

git commit -m "feat(comments): implement comment APIs"
```

**Step 6 — Push**

```bash
git push -u origin feature/comments
```

**Step 7 — Create pull request**

```text
feature/comments → main

Reviewer: You
```

You review the implementation, request corrections if necessary, and approve the merge once tests pass.

---

# 6. Shared file ownership

This will reduce Git conflicts considerably.

| File or directory | Owner |
|---|---|
| `config/settings.py` | You |
| `config/urls.py` | You |
| `pyproject.toml` | You |
| `uv.lock` | You |
| `.env.example` | You |
| `apps/common/permissions.py` | You |
| `apps/common/middleware.py` | Teammate |
| `apps/users/` | You |
| `apps/workspaces/models.py` | Coordinated, one developer at a time |
| `apps/workspaces/services.py` | You |
| `apps/workspaces/serializers.py` | Teammate, except membership serializers |
| `apps/documents/` | You, except assigned Tag files |
| `apps/comments/` | Teammate |
| `apps/audit/models.py` | You |
| `apps/audit/signals.py` | You |
| `apps/audit/views.py` | Teammate |
| `README.md` | Teammate |
| `postman/` | Teammate |

Separate membership serializers and views from workspace serializers and views if both developers need to work simultaneously.

# 7. What your teammate needs to learn

Your teammate does not need to master advanced Django architecture to complete their assigned tasks.

| Concept | Required knowledge |
|---|---|
| Django Models | Fields and relationships |
| Django ORM | `filter()`, `get()`, `create()`, `exists()` |
| Database migrations | `makemigrations`, `migrate` |
| DRF Serializers | ModelSerializer and validation |
| DRF Views | APIView or generic views |
| Permissions | Applying existing permission classes |
| Foreign Keys | Relationships between models |
| Many-to-Many | Tag relationships |
| Aggregation | `Count()` and `annotate()` |
| Middleware | Request-response lifecycle |
| Git | Branch, commit, push, pull request |
| Postman | API requests and testing |

You should retain responsibility for advanced transactions, row-level locking, race conditions, authentication architecture and authorization design.

# 8. Final execution strategy

| Milestone | You | Teammate |
|---|---|---|
| M1 | Foundation and User model | Local setup and Workspace model |
| M2 | Core schema and RBAC | Middleware and Tag model |
| M3 | Membership and Document lifecycle | Workspace and Comment APIs |
| M4 | Versioning and audit signals | Tags and Audit APIs |
| M5 | Advanced queries and security | Workspace summary and testing |
| M6 | Integration | Documentation and Postman |
| M7 | Final submission | Final submission |


