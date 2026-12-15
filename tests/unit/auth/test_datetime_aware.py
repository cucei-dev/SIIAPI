"""Regression tests: SQLModel >= 0.0.45 rejects naive datetimes on writes."""

import pytest

from app.modules.auth.repositories.refresh_token_repository import (
    RefreshTokenRepository,
)
from app.modules.auth.schemas import LoginData
from app.modules.auth.services.auth_service import AuthService
from app.modules.auth.services.refresh_token_service import RefreshTokenService
from app.modules.users.repositories.user_repository import UserRepository


@pytest.mark.unit
class TestLoginTimestamps:
    """Login must persist timezone-aware UTC timestamps."""

    def test_login_persists_aware_datetimes(self, session, test_user):
        user_repository = UserRepository(session)
        refresh_token_service = RefreshTokenService(
            RefreshTokenRepository(session), user_repository
        )
        service = AuthService(refresh_token_service, user_repository)

        response = service.login(
            LoginData(
                email=test_user.email,
                password="testpassword123",
                remember_me=False,
                user_agent="bruno",
                ip_address="127.0.0.1",
                audience="prod",
            )
        )

        assert response.access_token
        assert response.refresh_token

        session.refresh(test_user)
        assert test_user.last_login is not None
        assert test_user.last_login.tzinfo is not None

        refresh_tokens, total = refresh_token_service.list_refresh_tokens()
        assert total == 1
        assert refresh_tokens[0].created_at.tzinfo is not None
        assert refresh_tokens[0].expires_at.tzinfo is not None
