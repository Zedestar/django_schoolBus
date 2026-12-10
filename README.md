# School Bus Backend

GraphQL API for the school bus apps: parents, the teacher in charge and drivers.

## Tech Stack

- **Django 5.2** with settings split into `base`, `local` and `production`
- **Strawberry GraphQL**: one endpoint, `/graphql/`
- **JWT** access tokens with rotating refresh tokens
- **PostgreSQL** in production (SQLite locally when `DATABASE_URL` is empty)
- **Redis** as the shared cache in production
- **Gunicorn** behind **Nginx**; **WhiteNoise** serves the admin's static files

## Project Structure

```
school_bus/                 project package
  settings/
    base.py                 shared by every environment; reads .env
    local.py                development: DEBUG and GraphQL introspection on
    production.py           server: DEBUG off, HTTPS, secure cookies, needs REDIS_URL
  urls.py                   /admin/ and /graphql/
apps/
  common/                   shared by every app
    models.py               BaseModel: unique_id, created/updated at and by, is_active
    graphql/schema.py       merges every app's Query (schema.py) and Mutation (views.py)
    graphql/graphql_context.py   reads the signed-in user from the Authorization header
    decorators/permissions.py    @login_required(permissions=[...])
    utils/                  ID generator, client IP, unexpected-error responses
  dto/                      GraphQL types
    common/base.py          ResponseObjects, SingleResponse, ListResponse, paging, filters
    enums.py                SystemRole, LoginStatus, AuditAction
    accounts_dto.py
    core_auth_dto.py
  dto_builders/             model -> GraphQL object
  accounts/                 users and their profiles
    models.py               User; BaseProfile (abstract) -> ParentProfile, TeacherProfile, DriverProfile,
                            SchoolAdminProfile
    profiles.py             which profile each role has
    signals.py              profiles follow roles
    schema.py               me, getUsers, getUser
    views.py                createUser, updateMyProfile, updateUserProfile
    services/               users, profiles
  core_auth/                who may do what, and signing in
    models.py               Permission, PermissionGroup, Role, RolePermission, UserRole,
                            RefreshToken, UserSecurityState, UserLoginAudit
    schema.py               myAccess, getRoles, getPermissions
    views.py                login, refreshToken, logout, logoutEverywhere, assignUserRole, removeUserRole
    services/               auth, JWT, login lockout, permissions, roles
    seeds/                  the permissions and system roles
    backends.py, signals.py lockout for API and admin; permission cache
  audit/                    who changed what
    models.py               AuditLog
    signals.py              audits every model's create, update and delete automatically
    services/audit_service.py   AuditService.record, audit_as(user)
    schema.py               getAuditLogs
assets/responses.json       response codes (9000-9012)
deploy/                     Gunicorn, systemd, Nginx and cron files
```

### Adding an app

1. Create `apps/<name>/` with `apps.py` (`name = "apps.<name>"`), `models.py`, `admin.py`, `schema.py` (a
   `Query` class), `views.py` (a `Mutation` class) and `services/`.
2. Add `"apps.<name>"` to `LOCAL_APPS` in `school_bus/settings/base.py`.
3. Add `("apps.<name>", "Query", "Mutation")` to `module_classes` in `apps/common/graphql/schema.py`.
4. Put its GraphQL types in `apps/dto/<name>_dto.py` and its builders in `apps/dto_builders/<name>.py`.
5. Register every model in its `admin.py`.
6. Add its permissions to `apps/core_auth/seeds/permissions_seed.py` (and to roles in `roles_seed.py`), run
   `python manage.py seed_roles`, and guard resolvers with `@login_required(permissions=["<code>"])`.

## Setup (development)

```bash
python3.12 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

cp env.example .env           # then set SECRET_KEY and JWT_SECRET (see below)
python manage.py migrate
python manage.py seed_roles          # permissions + SCHOOL_ADMIN, TEACHER, DRIVER, PARENT
python manage.py createsuperuser
python manage.py runserver 0.0.0.0:8000
```

Generate the two secrets (use different values):

```bash
python -c "import secrets; print(secrets.token_urlsafe(50))"
```

The API is at `http://localhost:8000/graphql/`, with the GraphQL explorer when opened in a browser (development
only). Phones on the same network use the computer's address, e.g. `http://192.168.1.4:8000/graphql/`; add that
address to `ALLOWED_HOSTS`.

## Environment Variables

| Variable | Default | |
|---|---|---|
| `SECRET_KEY` | required | Django's secret |
| `JWT_SECRET` | required | signs access tokens; different from `SECRET_KEY` |
| `DEBUG` | `False` | `local` forces it on, `production` off |
| `ALLOWED_HOSTS` | empty | comma-separated host names |
| `CSRF_TRUSTED_ORIGINS` | empty | for the admin behind HTTPS, e.g. `https://api.example.com` |
| `CORS_ALLOWED_ORIGINS` | empty | web frontends only; mobile apps need nothing |
| `DATABASE_URL` | SQLite | e.g. `postgres://user:password@localhost:5432/school_bus` |
| `REDIS_URL` | empty | required in production, e.g. `redis://localhost:6379/0` |
| `TRUSTED_PROXY_COUNT` | `0` (`1` in production) | proxies in front of the app, for the real client IP |
| `TOKEN_EXPIRY_MINUTES` | `30` | access token lifetime |
| `REFRESH_TOKEN_EXPIRY_DAYS` | `7` | refresh token lifetime |
| `LOGIN_MAX_FAILED_ATTEMPTS` | `5` | failed logins before the account locks |
| `LOGIN_LOCKOUT_MINUTES` | `15` | how long it stays locked |
| `LOG_LEVEL` | `INFO` | |

## API

Every query and mutation answers in the same shape:

```graphql
response { id status code message }   # code 9001 = success; see assets/responses.json
data { ... }
page { totalPages currentPage itemsPerPage totalElements hasNext hasPrevious }   # lists only
```

| | Name | Who |
|---|---|---|
| mutation | `createUser(input, profilePic)` | anyone as PARENT; `user.create` for other roles |
| mutation | `updateMyProfile(input, profilePic)` | signed in |
| mutation | `updateUserProfile(userUuid, input, profilePic)` | `user.update` |
| mutation | `login(input: {username, password})` | anyone |
| mutation | `refreshToken(input: {refreshToken})` | anyone with a refresh token |
| mutation | `logout(input: {refreshToken})` | anyone with a refresh token |
| mutation | `logoutEverywhere` | signed in |
| mutation | `assignUserRole`, `removeUserRole(input: {userUuid, roleCode})` | `role.assign` |
| query | `me`, `myAccess` | signed in |
| query | `getUsers(filtering)`, `getUser(uuid)` | `user.view` |
| query | `getRoles`, `getPermissions` | `role.view` |
| query | `getAuditLogs(filtering)` | `audit.view` |

Profile pictures are sent as a multipart upload (GraphQL multipart request spec): JPEG, PNG or WEBP, at most 2 MB.

## Authentication

1. `login` returns an `accessToken` (30 minutes) and a `refreshToken` (7 days).
2. Send `Authorization: Bearer <accessToken>` with every request.
3. When a response has code **9011** (session expired), call `refreshToken`. It returns a new pair, and the old
   refresh token stops working: always keep the newest one.
4. If an old refresh token is used again, the backend treats it as stolen and ends **every** session of that user.
5. `logout` ends this device's session; `logoutEverywhere` ends all of them.

Only a hash of each refresh token is stored.

### Roles and permissions

What someone may do comes from their roles: a user holds roles (`UserRole`), a role grants permissions
(`RolePermission`), and resolvers check permission codes. The system roles are seeded by `seed_roles`:

| Role | Starts with |
|---|---|
| SCHOOL_ADMIN | `user.view`, `user.create`, `user.update`, `role.view`, `role.assign`, `audit.view` |
| TEACHER | `user.view` |
| DRIVER | none yet |
| PARENT | none yet; the only role anyone may register with |

Rules: you can only give or take a role whose permissions you all hold yourself, and you cannot change your own
roles. Superusers pass every check. Roles and their permissions can be changed in the admin; changes apply at once.

### Profiles

Each type of user has a profile, and a user's type is their role. `BaseProfile` (abstract) holds the general
information; each type's profile inherits it and adds its own fields:

| Profile | Its own fields |
|---|---|
| all (`BaseProfile`) | picture, middle name, gender, date of birth (age is calculated), NIDA, alternative phone, address |
| `ParentProfile` | occupation, workplace |
| `TeacherProfile` | employee number, TSC number, qualification |
| `DriverProfile` | licence number (unique), class, expiry date, years of experience; `isLicenseValid` |
| `SchoolAdminProfile` | employee number, position |

- Giving a role creates its profile; taking it away makes the profile inactive (kept for history); giving it back
  makes it active again.
- Someone with two types (e.g. a teacher who is also a parent) has two profiles. A new profile copies the general
  information of the existing one, and updating the general information updates all of them.
- The NIDA number is shown only to the user themself and to holders of `user.update`, and is masked in the audit.

Email and phone number belong to the user (one per person) with `isEmailVerified` and `isPhoneVerified`. Changing
either one sets its flag back to not verified; users cannot set the flags themselves.

### Login lockout

After 5 failed logins in a row the account is locked for 15 minutes, for the API and the admin alike. Each failure
says how many attempts are left. Unknown usernames get exactly the same answers, so the replies do not reveal which
accounts exist. An administrator can unlock accounts early in the admin (**Users** -> *Unlock selected accounts*).
Every attempt is kept in **User login audits**.

## Audit

Every create, update and delete of every model is recorded in `AuditLog` automatically: no app has to do anything.

| Recorded | How |
|---|---|
| what | action, app, model, the record's uuid, and each changed field's old and new value |
| who | the signed-in user: from the JWT for API calls, from the session for the admin. `anonymous` for a request with no one signed in, `system` for commands and scripts |
| from where, when | client IP, timestamp |

- Passwords, token hashes and NIDA numbers are recorded as `(hidden)`.
- Entries are written in the same transaction as the change: a rolled-back change leaves no entry.
- Not audited (noise or logged elsewhere): login attempts (`UserLoginAudit`), refresh tokens, lockout counters,
  sessions.
- The signals cannot see `QuerySet.update()` or `bulk_create()`. For audited models save rows one by one, or call
  `AuditService.record(...)` yourself.
- Scripts and management commands: wrap changes in `with audit_as(user):` to record who ran them.

`getAuditLogs(filtering: {objectId})` gives one record's whole history; `{performedByUuid}` everything one user did.

## Deployment

On an Ubuntu server with PostgreSQL, Redis and Nginx installed, the code in `/srv/school_bus`:

```bash
python3.12 -m venv venv && venv/bin/pip install -r requirements.txt
cp env.example .env           # production values: new secrets, DATABASE_URL, REDIS_URL, ALLOWED_HOSTS

export DJANGO_SETTINGS_MODULE=school_bus.settings.production
venv/bin/python manage.py check --deploy
venv/bin/python manage.py migrate
venv/bin/python manage.py seed_roles
venv/bin/python manage.py collectstatic --noinput
venv/bin/python manage.py createsuperuser
```

Then:

1. **Gunicorn as a service:** copy `deploy/school_bus.service` to `/etc/systemd/system/` and
   `sudo systemctl enable --now school_bus`.
2. **Nginx with HTTPS:** copy `deploy/nginx.conf` to `/etc/nginx/sites-available/school_bus`, link it into
   `sites-enabled`, set `server_name`, and run `sudo certbot --nginx`. Nginx also serves `/media/`.
3. **Cron:** add the line in `deploy/crontab` to clear expired refresh tokens daily.

To deploy a new version: pull, `pip install -r requirements.txt`, `migrate`, `seed_roles`, `collectstatic`, then
`sudo systemctl restart school_bus`.
