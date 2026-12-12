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

**Status:** Complete on `develop`. The original merge-to-`main` milestone is still open.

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

**Status:** Complete on `develop`. The Workspace, WorkspaceMember, Document, and DocumentVersion migrations were verified as applied in the configured PostgreSQL database. It contained no workspace rows requiring a membership backfill.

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
- The shared user model is `users.User`. Reference it with `settings.AUTH_USER_MODEL` in foreign keys. Workspace migration `0002` brings the name limit to 255 characters and the owner deletion behavior to `CASCADE`, as specified in the Overview. It builds on the existing `0001`, which includes workspace membership.
- `POST /api/users/` takes `first_name`, `last_name`, `email`, `phone`, and `password`. Use email and password as Basic Auth credentials in local Postman. Use HTTPS when sending Basic Auth credentials over a network. `GET /api/users/{id}/` is available to the account owner and Django staff. Use the authenticated `request.user` as the acting identity.
- `audit_logs.AuditLog` stores the actor, action, model name, object ID, and timestamp. The retrieval endpoint also needs an agreed access policy and document-to-workspace scope. The schema is available now so the teammate can prepare the serializer and filter contract.
- WorkspaceMember, Document, the shared role permissions, and the atomic workspace creation service are ready for the teammate’s Workspace, Comment, and Tag endpoints.

### Post-Workspace implementation plan

Start every feature branch from the latest `develop` before editing. Verify each branch, commit only its feature changes, then merge it back into `develop`. Treat the following as the dependency order. The audit signal and document lifecycle work can be developed in parallel once the Document schema exists, with the signal merged before document writes go live.

| Merge order | Branch and owner | Status | Deliverable and exit check |
|---|---|---|---|
| 1 | `feature/workspace-schema` · Teammate | **Complete** | Workspace model and admin integrated. The Workspace API branch adds the follow-up migration to align the fields with the Overview. |
| 2 | `feature/core-schema` · You | **Complete** | Added WorkspaceMember, Document, and DocumentVersion, with membership and version uniqueness. Reviewed the migration SQL and verified migrations on both the configured PostgreSQL database and a fresh PostgreSQL database. |
| 3 | `feature/auth-rbac` · You | **Complete** | Shared permissions, queryset scope, and atomic Workspace creation service are in use by the Workspace APIs. The PostgreSQL suite covers roles across workspaces, inactive workspace restrictions, staff isolation, and rollback. |
| 4 | `feature/membership` · You | **Complete** | GET and POST membership routes enforce workspace scope and role rules. PostgreSQL tests verify that duplicate and concurrent inserts return `409`. |
| 5 | `feature/audit-signals` · You | **Complete** | A synchronous Document `post_save` receiver records creation and update events. Tests cover both successful events and rollback when saving the audit or snapshot fails. |
| 6 | `feature/document-lifecycle` · Teammate | **Complete** | Creation, update, and ordered version history are available. Document saves, audit events, and snapshots share one transaction. PostgreSQL tests cover rollback and version allocation under concurrency. |
| 7 | `feature/audit-api` · Teammate | Pending | Add read-only audit queries with actor and date filters. Verify workspace scoping and both document events in Postman. |
| 8 | `feature/document-queries` · You | **Implemented** | Listing, workspace, status and tag filters, title search, and document statistics are available. |

#### Workspace role policy

| Operation | Admin | Editor | Viewer |
|---|---|---|---|
| Read workspace, members, summary, documents, versions, stats, and comments | Yes | Yes | Yes |
| Add members | Yes | No | No |
| Create or update documents, attach tags, post comments or replies | Yes | Yes | No |
| Read audit events for the workspace | Yes | No | No |

- Every authenticated user can create a workspace and becomes its first admin. Workspace roles come from the membership row for that workspace. Django staff status grants access to Django Admin according to its permissions and does not grant a workspace role.
- Inactive workspaces retain member reads and block mutations. Global tag creation has no workspace target. Confirm its policy separately from attaching tags to a document.
- Scope list and detail querysets through `get_queryset()`, and use `get_object()` so detail actions apply object permissions. A caller outside the workspace receives a scoped `404` on detail routes, and a member without the required role receives `403`. For a create or attachment that takes a document or workspace ID, authorize that target before writing. Use `request.user` for identity. [DRF permissions](https://www.django-rest-framework.org/api-guide/permissions/) · [DRF generic view hooks](https://www.django-rest-framework.org/api-guide/generic-views/)
- Test a user who is admin in one workspace and viewer in another, an unrelated authenticated user, anonymous access, an inactive workspace, spoofed actor fields, and attempts to pass a cross-workspace document or comment ID.

## Phase 3 — Authentication and RBAC

**Branch:** `feature/auth-rbac`

**Status:** Complete. User APIs and authentication were implemented in the first handoff. The Workspace APIs use the shared authorization and creation service.

Use these interfaces when implementing the workspace and collaboration APIs.

```python
from common.permissions import IsWorkspaceMember, scope_to_workspaces
from workspaces.models import Workspace

# Inside the Workspace viewset:
permission_classes = [IsWorkspaceMember]

def get_queryset(self):
    return scope_to_workspaces(
        Workspace.objects.all(), self.request.user, workspace_lookup="pk"
    )
```

- Use `IsAuthenticated` for Workspace creation and call `create_workspace(owner=request.user, name=..., description=...)` from the serializer’s create method using validated fields. Keep owner and active state server-managed. Django Admin disallows Workspace creation and owner reassignment.
- Use `IsWorkspaceMember` for member-readable routes, `CanEditWorkspace` for editor and admin writes, and `IsWorkspaceAdmin` for admin-only actions. The shared classes handle Workspace and objects with a direct `.workspace` relation.
- For Document querysets, use the default `workspace_id` lookup. For Comment querysets, use `workspace_lookup="document__workspace_id"`. For creates and custom actions, resolve the target from a scoped queryset and call `self.check_object_permissions(request, workspace)` before the mutation.

## Phase 4 — Membership management

**Branch:** `feature/membership`

**Status:** Complete. Both routes are available at `/api/workspaces/{workspace_id}/members/`.

- GET returns `200` for workspace members in all three roles. Each result includes the membership ID, the user's ID and display name, their role, and when they joined.
- POST accepts `{"user": "<user UUID>", "role": "editor"}` and returns `201` for a workspace admin. Invalid users and roles return `400`. Duplicate memberships return `409`, and the original role stays in place.
- Unauthenticated requests return `401`. Users outside the workspace receive `404`. Editors and viewers receive `403` on POST, as do admins attempting to add a member to an inactive workspace.

## Phase 5 — Document lifecycle

**Branch:** `feature/document-lifecycle`

**Status:** Complete. Document POST and PUT save the audit event and version snapshot in the same transaction. Workspace members can read version history in ascending version order.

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

### Checking audit records now and after the API ships

The `AuditLog` table records events from Document saves. Creating a user does not add an audit row. The audit retrieval API is still pending.

```bash
uv run python manage.py shell -c 'from audit_logs.models import AuditLog; print("Total:", AuditLog.objects.count()); print(list(AuditLog.objects.order_by("-timestamp").values("timestamp", "action", "model_name", "object_id", "actor_id")[:10]))'
```

For the proposed read policy, scope records to documents in workspaces where the caller is an admin. `object_id` is a string, so match audit records with `model_name="Document"` against authorized document UUIDs cast to text in a database query. Exclude rows whose documents can no longer be resolved from the workspace API. A requirement to expose retained events for deleted documents would need durable workspace attribution and a separate access decision.

Once both branches are merged, create a document as a workspace admin and update it, then call `GET /api/audit-logs/` as that admin in Postman. Check for exactly one `created` and one `updated` event for the document UUID. Verify that an editor can update the document without gaining audit read access and that logging rolls back if snapshot creation fails.

## Phase 7 — Advanced queries and optimization

**Branch:** `feature/document-queries`

**Document stats:** `GET /api/documents/{id}/stats/` returns `version_count`, `comment_count` (including replies), and `contributor_count` (distinct non-null version savers). It is available to workspace members. The Comment schema and first migration are ready for the comment API.

**Tag filtering:** Use `GET /api/documents/?tag=python`. Repeat `tag` or `search` to match any value in that group. Workspace, status, tag, and title filters combine with AND.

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

**Status:** Complete and merged into `develop` through `feature/core-schema`.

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

**Status:** Complete for workspace create and detail. Authenticated users can create workspaces, and members can retrieve them. Workspace summary is tracked separately.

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

**Dependency:** The Document model, shared RBAC, and Comment schema are already available. Start with the comment serializer and endpoints on `feature/comments`.

## Phase 5 — Tag management

**Branch:** `feature/tags`

**Status:** Implemented and covered by API tests. Apply the Tag migration before testing in Postman. Authenticated users can create a tag through `POST /api/tags/`. Workspace admins and editors can attach it through `POST /api/documents/{id}/tags/` using `{"tag_ids": ["<tag UUID>"]}`.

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

The many-to-many relationship is defined on `tags.Tag`. Attaching tags leaves document version history unchanged.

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


