.. _swagger:

API documentation
=================

Explore the Clock API using `Swagger UI <https://backend.clock.uni-frankfurt.de/swagger/>`_
or `ReDoc <https://backend.clock.uni-frankfurt.de/redoc/>`_. The OpenAPI 3 schema is
available as `JSON <https://backend.clock.uni-frankfurt.de/swagger.json>`_ and
`YAML <https://backend.clock.uni-frankfurt.de/swagger.yaml>`_.

Send ``application/json`` for POST, PUT and PATCH requests to contracts,
shifts and clocked-in shifts. Omit ``user``, ``created_by`` and ``modified_by``.
The server sets these fields from the authenticated user and preserves the
original creator on PATCH.

``GET /clockedinshifts/`` returns the current shift as a single object.
If the user is not clocked in, the endpoint returns HTTP 404 with a JSON
object containing a ``detail`` message.

The Djoser activation, password and email actions return HTTP 204 with no
response body on success. For ``POST /auth/users/resend_activation/``, a missing or
invalid email address returns HTTP 400 with a JSON object containing an ``email``
list of error messages. For a valid email address, the response body is empty.
The status is HTTP 400 when activation emails are disabled (the default) and
HTTP 204 when enabled.

With the backend environment configured, generate and validate the schema locally::

    poetry run python manage.py spectacular --file schema.yaml --validate

The test suite also validates the schema served by the application and checks
both documentation pages. Run these checks with::

    poetry run pytest api/tests/test_api_docs.py
