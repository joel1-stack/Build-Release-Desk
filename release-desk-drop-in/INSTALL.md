# Release Desk: API + frontend drop-in

1. Copy `apps/desk_api/` into your project's `apps/` folder (keep `apps/__init__.py` if you have it).
2. `settings.py`:
   INSTALLED_APPS += ["rest_framework", "rest_framework.authtoken", "apps.desk_api"]
   REST_FRAMEWORK = {
     "DEFAULT_AUTHENTICATION_CLASSES": ["rest_framework.authentication.TokenAuthentication"],
     "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
   }
3. Root `urls.py`:
   path("api/v1/", include("apps.desk_api.urls")),
   # serve the frontend at /app/
   path("app/", lambda r: FileResponse(open(BASE_DIR / "static/app/index.html", "rb"))),   # from django.http import FileResponse
4. Copy `frontend/index.html` to `static/app/index.html`.
5. `python manage.py makemigrations desk_api && python manage.py migrate`
6. `python manage.py runserver`, open http://localhost:8000/app/ and create an account.

Frontend on another host (for example Vite on :5173)? Set `window.RD_API = "http://localhost:8000/api/v1"`
before the script and add django-cors-headers.

Daraja callback URL for a workspace: /api/v1/webhooks/daraja/<workspace.webhook_token>/ (the token is the secret).
