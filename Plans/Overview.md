# CollabDocs — Project Overview

**Source:** Airtribe Module 10, CollabDocs – Collaborative Document Platform, uploaded screenshot PDF, page 1, sections 1–6. **Deadline:** Dec 12, 11:30 PM IST (assumed 2026 from current context). Group core project. Companion: [Plan.md](Plan.md).

## 1. Objective and scope

Build an API-only collaborative document platform: create users and workspaces, add collaborators with roles, create and update documents with immutable content snapshots, discuss documents using threaded comments, attach tags, and inspect audit logs and counts. Postman is the client. Django REST Framework (DRF), Django ORM and PostgreSQL are required. Demonstrate Python OOP, models/migrations, serializers, ViewSets, QuerySets, filtering, aggregations, transactions, middleware and signals.

**Out of scope:** frontend (explicit); real-time editing, CRDT/OT, WebSockets, email invitations, version restoration, deployment, microservices and background queues (not requested). Adding an existing user to a workspace is the invitation workflow in the endpoint list.

## 2. Users and access

Roles required by the brief: admin, editor, viewer. Exact permission matrix and authentication protocol are unspecified. Proposed conservative policy below; confirm with mentor before treating it as a grading requirement.

| Operation | Admin | Editor | Viewer |
|---|---|---|---|
| Read workspace, members, summary, documents, versions, stats, comments | Yes | Yes | Yes |
| Add workspace member | Yes | No | No |
| Create/update document, attach tags | Yes | Yes | No |
| Comment/reply | Yes | Yes | No (proposed) |
| Audit log read | Restricted to trusted operator or explicitly authorized scope | No | No |

Use real authenticated identity mapped to the required User record if authentication is expected. Do not silently trust an arbitrary actor UUID as authentication. If the mentor expects only Postman-supplied IDs, document that as a local demonstration mode, not secure RBAC. Account creation and user lookup access, global tag creation, inactive workspace behavior, and viewer commenting need confirmation. Proposed: inactive workspaces reject mutations; scope all document reads and writes to membership; no arbitrary owner/creator reassignment. Avoid exposing email/phone to unrelated users.

## 3. User flows

```mermaid
flowchart TD
 A[Create user] --> B[Create workspace]
 B --> C[Owner automatically added as admin]
 C --> D[Admin adds existing user with role]
 D --> E{Authorized to write?}
 E -->|Yes| F[Create document and version 1]
 F --> G[Update document and append version]
 G --> H[Read ordered version history]
 F --> I[Create or attach tags]
 F --> J[Add comment or threaded reply]
 E -->|Read only| K[List and filter documents]
 K --> H
 F --> L[Document stats / workspace summary]
 G --> M[Audit log created by signal]
 E -->|Nonmember| N[Reject access]
```

### Atomic write sequences

```mermaid
sequenceDiagram
 participant P as Postman
 participant V as Workspace ViewSet
 participant DB as PostgreSQL
 P->>V: POST /api/workspaces/
 V->>V: Validate owner and name
 V->>DB: BEGIN
 V->>DB: Insert Workspace
 V->>DB: Insert WorkspaceMember admin
 alt Both succeed
 DB-->>V: COMMIT
 V-->>P: 201
 else Either fails
 DB-->>V: ROLLBACK
 V-->>P: Meaningful error
 end
```

```mermaid
sequenceDiagram
 participant P as Postman
 participant V as Document ViewSet
 participant S as post_save signal
 participant DB as PostgreSQL
 P->>V: POST or PUT document
 V->>V: Validate payload and membership
 V->>DB: BEGIN; lock existing document on update
 V->>DB: Save Document
 V->>S: post_save(instance, created)
 S->>DB: Insert AuditLog synchronously
 V->>DB: Count versions + 1; insert snapshot
 alt All succeed
 DB-->>V: COMMIT
 V-->>P: 201 or 200
 else Any write fails
 DB-->>V: ROLLBACK all writes including audit
 V-->>P: Appropriate error
 end
```

## 4. Architecture (proposed modular monolith)

```mermaid
flowchart TD
 P[Postman] --> M[Request logging middleware]
 M --> R[DRF DefaultRouter]
 R --> V[ModelViewSets and custom actions]
 V --> A[Authentication and workspace permission checks]
 A --> S[ModelSerializers and custom validation]
 S --> T[Atomic write services / ViewSet overrides]
 V --> Q[Scoped querysets and aggregations]
 T --> O[Django ORM]
 Q --> O
 O --> D[(PostgreSQL)]
 O --> G[Document post_save signal]
 G --> O
```

Recommended apps: `users`, `workspaces`, `documents` (Document, DocumentVersion, Comment, Tag), `audit`, and `config`. Keep business rules in small service functions called from ViewSet create/update overrides; serializers validate and shape data, not HTTP routing. Use ModelViewSet and DefaultRouter; restrict unrequested methods/actions so they cannot bypass versioning or permissions. Add middleware in settings and register signals via AppConfig.ready(). Use a single database and synchronous transactions.

```text
collabdocs/
  manage.py
  config/                # settings, urls, middleware
  users/                 # models, serializers, views, tests, migrations
  workspaces/            # membership, permissions, services, API, tests
  documents/             # documents, versions, comments, tags, API, tests
  audit/                 # AuditLog, signals, read API, tests
  requirements.txt
  .env.example
  .gitignore
  README.md
  Overview.md
  Plan.md
  CollabDocs.postman_collection.json
```

## 5. Data model specification (source section 2)

All eight models: `id = UUIDField(primary_key=True, default=uuid.uuid4, editable=False)`. Use callable default, not `uuid.uuid4()`. Timestamp types are DateTimeField.

| Model | Required fields other than ID | Constraints and relations |
|---|---|---|
| User | first_name CharField(50); last_name CharField(50); email CharField(254); phone CharField(15); created_at auto_now_add | email and phone unique; email explicitly CharField, not EmailField |
| Workspace | name CharField(255); owner FK User; is_active BooleanField(default=True); created_at auto_now_add | owner CASCADE; owner also member with admin role |
| WorkspaceMember | workspace FK; user FK; role CharField TextChoices; joined_at auto_now_add | both CASCADE; unique (workspace,user) in Meta, name `unique_workspace_member`; admin/editor/viewer |
| Document | title CharField(255); content TextField; workspace FK; created_by FK User; status CharField TextChoices; updated_at auto_now | workspace CASCADE; created_by SET_NULL/null=True; draft/published/archived; every save creates version |
| DocumentVersion | document FK; content TextField; version_number PositiveIntegerField; saved_by FK User; saved_at auto_now_add | document CASCADE; saved_by SET_NULL/null=True; per-document count + 1 within atomic block |
| Comment | document FK; author FK User; content TextField; parent FK self; created_at auto_now_add | document CASCADE; author SET_NULL/null=True; parent SET_NULL/null=True/blank=True, related_name='replies' |
| Tag | name CharField(100); documents ManyToManyField(Document, related_name='tags', blank=True) | name unique; declare M2M on Tag, not Document |
| AuditLog | actor FK User; action CharField(50); model_name CharField(100); object_id CharField(100); timestamp auto_now_add | actor SET_NULL/null=True; object_id UUID string; action created/updated; model_name Document |

Use `related_name='versions'` for DocumentVersion.document to match source counting expression. Proposed other reverse names: members, documents, comments. Use enum constants, not raw role/status strings in business logic. Proposed default document status draft (source does not specify default).

```mermaid
erDiagram
 USER ||--o{ WORKSPACE : owns
 USER ||--o{ WORKSPACE_MEMBER : joins
 WORKSPACE ||--o{ WORKSPACE_MEMBER : contains
 WORKSPACE ||--o{ DOCUMENT : contains
 USER |o--o{ DOCUMENT : creates
 DOCUMENT ||--o{ DOCUMENT_VERSION : snapshots
 USER |o--o{ DOCUMENT_VERSION : saves
 DOCUMENT ||--o{ COMMENT : has
 USER |o--o{ COMMENT : authors
 COMMENT |o--o{ COMMENT : replies
 TAG }o--o{ DOCUMENT : labels
 USER |o--o{ AUDIT_LOG : actor
```

AuditLog.object_id is a string, not a Document foreign key. Django manages the automatic M2M join table.

## 6. Complete API contract (17 required operations)

Paths/methods and concepts below are source requirements; payload keys, query parameter names (except `document` in comment list), response shapes and policies are proposed implementation contracts.

| ID | Method/path | Behavior / ORM concept | Success |
|---|---|---|---|
| U1 | POST /api/users/ | Create user; ModelSerializer + validation | 201 |
| U2 | GET /api/users/{id}/ | UUID user lookup | 200 |
| W1 | POST /api/workspaces/ | Create workspace and owner admin atomically; override create | 201 |
| W2 | GET /api/workspaces/{id}/ | Workspace and member count; annotate Count | 200 |
| W3 | POST /api/workspaces/{id}/members/ | Add existing user + role; unique violation 409 | 201 |
| W4 | GET /api/workspaces/{id}/members/ | List nested members and roles; select_related | 200 |
| W5 | GET /api/workspaces/{id}/summary/ | Doc count, member count, total comments; aggregate/annotate Count | 200 |
| D1 | POST /api/documents/ | Create document and first version atomically | 201 |
| D2 | PUT /api/documents/{id}/ | Update document content and create new snapshot atomically; override update | 200 |
| D3 | GET /api/documents/ | Filter workspace/status/tag name, title search; Q, filter, icontains | 200 |
| D4 | GET /api/documents/{id}/versions/ | Ordered version history; filter, order_by, reverse FK | 200 |
| D5 | GET /api/documents/{id}/stats/ | Version, comment, contributor counts; aggregate/annotate Count | 200 |
| D6 | POST /api/documents/{id}/tags/ | Attach one or more tags using M2M.add | 200 (proposed) |
| C1 | POST /api/comments/ | Create comment or reply; self FK, validation | 201 |
| C2 | GET /api/comments/?document={id} | Threaded comments for document; select_related | 200 |
| T1 | POST /api/tags/ | Create unique tag | 201 |
| A1 | GET /api/audit-logs/ | Filter actor ID and date range, gte/lte | 200 |

Use @action for members, summary, versions, stats and tags. GET/POST members can share one action with method dispatch or DRF method mapping. No extra DELETE/PATCH endpoints unless explicitly approved.

### Proposed request contracts

```json
{"first_name":"Asha","last_name":"Shah","email":"asha@example.com","phone":"9999999999"}
```

- W1: `{ "name": "Engineering", "owner": "<user UUID>" }` (derive/verify owner against authenticated actor).
- W3: `{ "user": "<user UUID>", "role": "editor" }`.
- D1: `{ "title": "API Design", "content": "Initial draft", "workspace": "<UUID>", "created_by": "<UUID>", "status": "draft" }` (derive/verify creator).
- D2: `{ "title": "API Design", "content": "Revised draft", "status": "published" }`; workspace and created_by immutable by proposed policy; saver comes from acting identity. PUT contract must be documented consistently.
- D6: `{ "tag_ids": ["<tag UUID>"] }`; validate all before adding; duplicate attachment is idempotent.
- C1: `{ "document": "<UUID>", "author": "<UUID>", "content": "Review this", "parent": null }`; reply uses parent UUID in same document.
- T1: `{ "name": "python" }`.

D3 query example: `?workspace=<UUID>&status=draft&tag=python&search=api`. Apply AND across independent filters; use Q OR for search (e.g. title contains term OR exact alternative title token criteria; proposed useful extension: content search if approved). To satisfy meaningful OR without expanding source scope, support multiple title search terms OR-ed with Q. Apply `distinct()` to avoid duplicates from tags. Support `__in` for multiple statuses or tag names. A1 example: `?actor=<UUID>&date_from=2026-12-10T00:00:00Z&date_to=2026-12-12T23:59:59Z`.

W5 proposed response keys: `document_count`, `member_count`, `total_comments`. D5: `version_count`, `comment_count`, `contributor_count` (distinct non-null version savers, clarify whether comment authors count). C2: top-level comments with nested `replies`, deterministic chronological order. D4: ascending version_number. Use at least two SerializerMethodField instances, e.g. comment replies and workspace member display name (with selected user). Avoid queries per serialized row.

## 7. Validation, integrity and error handling

- Custom User serializer validation for email format despite CharField; phone format/length; duplicate uniqueness. Comment serializer validates parent belongs to same document and content is nonblank. Validate roles/status choices, UUIDs, filter dates, and tag IDs.
- Return meaningful 400 validation errors, 404 missing resource, 409 duplicate workspace membership (required); proposed 401/403 for auth/access, 400 for malformed IDs or filters. Explicitly handle DoesNotExist and IntegrityError. Catch IntegrityError outside the relevant atomic block; don't swallow database errors or label unrelated constraints as duplicates.
- W1: workspace and admin membership in one transaction. D1/D2: document save, version snapshot and synchronous audit signal in same transaction. Do not defer audit via on_commit. No direct Document saves outside this path; avoid bulk update and unguarded Django admin saves.
- Source explicitly requests `instance._state.adding` inside post_save to distinguish creation/update. **Technical conflict:** Django sets this flag false before sending post_save. Use the signal's `created` argument (or capture `_state.adding` before save in pre_save if literal use is required). Confirm with mentor. Record source-required actor = `instance.created_by` even on update; actual editor identity can be captured separately only if approved. Version.saved_by should reflect acting saver.
- Version numbering: source requires `document.versions.count() + 1`; serialize concurrent writes via `select_for_update()` inside transaction before saving existing Document. Proposed additional UniqueConstraint(document, version_number); never delete historical versions individually. Test concurrent writes on PostgreSQL, not SQLite.

## 8. ORM performance and middleware

- `select_related` on nested FK outputs (owner, member user, workspace, created_by, saved_by, author, actor as applicable). `prefetch_related` for M2M tags or nested children when needed. For arbitrary-depth threaded comments, fetch all authorized document comments once with author joined and build in-memory parent-to-children mapping (avoid recursive query N+1).
- Use `filter()` with `__gte`, `__lte`, `__in`, `__icontains`, Q OR, query params; `values_list(..., flat=True)` when only IDs needed (e.g. membership workspace IDs or tag ID validation).
- W2, W5, D5 must use Count via annotate/aggregate. Avoid multiplied join counts using distinct Count or separate scoped aggregates. Contributor count excludes null saver; test with multiple members, versions and comments.
- Middleware class implements `__init__(self, get_response)` and `__call__(self, request)`. Capture monotonic/perf_counter time before and after response; print method, endpoint path, response status and elapsed ms for each request. Register in settings.MIDDLEWARE. Avoid logging secrets or bodies.
- Suggested indexes only after inspecting queries: document(workspace,status), version(document,version_number), audit(actor,timestamp). UUID and FK indexes come from Django where applicable.

## 9. Nonfunctional and deliverable requirements

Integrity, correct HTTP status/messages, query efficiency, maintainability and reproducible setup are required. No throughput/SLA target is stated; do not invent one. PostgreSQL config via .env, pinned requirements.txt, committed migrations, README setup/run/migrate steps, public GitHub repository, .env.example without secrets, root Postman JSON covering 17 operations (sample POST/PUT bodies, six resource folders), and a 5–10 minute screen-recorded demo with audio. Demo must show rollback, middleware logs, at least one aggregation and audit signal after update. Upload to Loom/Google Drive and link in README. Submit GitHub and video links and include collection in repository. See Plan.md for implementation and rubric verification.
