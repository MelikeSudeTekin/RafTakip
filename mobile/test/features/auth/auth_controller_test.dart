import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:raftakip_mobile/core/error/api_exception.dart';
import 'package:raftakip_mobile/features/auth/data/auth_repository_impl.dart';
import 'package:raftakip_mobile/features/auth/domain/auth_models.dart';
import 'package:raftakip_mobile/features/auth/domain/auth_repository.dart';
import 'package:raftakip_mobile/features/auth/presentation/auth_controller.dart';

class _FakeAuthRepository implements AuthRepository {
  AuthUser? userToReturn;
  Object? errorToThrow;
  bool loggedOut = false;

  @override
  Future<AuthUser> login({
    required String username,
    required String password,
  }) async {
    if (errorToThrow != null) {
      throw errorToThrow!;
    }
    return userToReturn!;
  }

  @override
  Future<AuthUser?> restoreSession() async {
    if (errorToThrow != null) {
      throw errorToThrow!;
    }
    return userToReturn;
  }

  @override
  Future<void> logout() async {
    loggedOut = true;
  }
}

const _sampleUser = AuthUser(
  id: 1,
  username: 'personel1',
  email: 'personel1@example.com',
  firstName: 'Ayşe',
  lastName: 'Yılmaz',
  role: 'STAFF',
  store: StoreSummary(
    id: 1,
    code: 'IST-01',
    name: 'Kadıköy Şube',
    timezone: 'Europe/Istanbul',
    warningDays: 7,
    criticalDays: 3,
    isActive: true,
  ),
  isActive: true,
);

void main() {
  test('initialize moves to unauthenticated when no session exists', () async {
    final fakeRepo = _FakeAuthRepository();
    final container = ProviderContainer(
      overrides: [authRepositoryProvider.overrideWithValue(fakeRepo)],
    );
    addTearDown(container.dispose);

    await container.read(authControllerProvider.notifier).initialize();

    expect(container.read(authControllerProvider), isA<AuthUnauthenticated>());
  });

  test('login transitions to authenticated on success', () async {
    final fakeRepo = _FakeAuthRepository()..userToReturn = _sampleUser;
    final container = ProviderContainer(
      overrides: [authRepositoryProvider.overrideWithValue(fakeRepo)],
    );
    addTearDown(container.dispose);

    await container
        .read(authControllerProvider.notifier)
        .login(username: 'personel1', password: 'secret');

    final state = container.read(authControllerProvider);
    expect(state, isA<AuthAuthenticated>());
    expect((state as AuthAuthenticated).user.username, 'personel1');
  });

  test('login exposes Turkish error message on ApiException', () async {
    final fakeRepo = _FakeAuthRepository()
      ..errorToThrow = const ApiException(
        message: 'Kullanıcı adı veya parola hatalı.',
        statusCode: 401,
      );
    final container = ProviderContainer(
      overrides: [authRepositoryProvider.overrideWithValue(fakeRepo)],
    );
    addTearDown(container.dispose);

    await container
        .read(authControllerProvider.notifier)
        .login(username: 'personel1', password: 'wrong');

    final state = container.read(authControllerProvider);
    expect(state, isA<AuthUnauthenticated>());
    expect(
      (state as AuthUnauthenticated).errorMessage,
      'Kullanıcı adı veya parola hatalı.',
    );
  });

  test('logout clears session and returns to unauthenticated', () async {
    final fakeRepo = _FakeAuthRepository()..userToReturn = _sampleUser;
    final container = ProviderContainer(
      overrides: [authRepositoryProvider.overrideWithValue(fakeRepo)],
    );
    addTearDown(container.dispose);

    await container
        .read(authControllerProvider.notifier)
        .login(username: 'personel1', password: 'secret');
    await container.read(authControllerProvider.notifier).logout();

    expect(fakeRepo.loggedOut, isTrue);
    expect(container.read(authControllerProvider), isA<AuthUnauthenticated>());
  });
}
