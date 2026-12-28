import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'package:raftakip_mobile/core/error/api_exception.dart';
import 'package:raftakip_mobile/core/network/dio_client.dart';
import 'package:raftakip_mobile/features/auth/data/auth_repository_impl.dart';
import 'package:raftakip_mobile/features/auth/domain/auth_models.dart';
import 'package:raftakip_mobile/features/auth/domain/auth_repository.dart';

sealed class AuthState {
  const AuthState();
}

final class AuthChecking extends AuthState {
  const AuthChecking();
}

final class AuthUnauthenticated extends AuthState {
  const AuthUnauthenticated({this.errorMessage, this.isSubmitting = false});

  final String? errorMessage;
  final bool isSubmitting;
}

final class AuthAuthenticated extends AuthState {
  const AuthAuthenticated({required this.user, this.isLoggingOut = false});

  final AuthUser user;
  final bool isLoggingOut;
}

class AuthController extends Notifier<AuthState> {
  AuthRepository get _repository => ref.read(authRepositoryProvider);

  @override
  AuthState build() {
    ref.listen<int>(sessionExpiredSignalProvider, (previous, next) {
      if (previous != null && next > previous) {
        state = const AuthUnauthenticated(
          errorMessage: 'Oturumunuz sona erdi. Lütfen tekrar giriş yapın.',
        );
      }
    });
    return const AuthChecking();
  }

  Future<void> initialize() async {
    state = const AuthChecking();
    try {
      final user = await _repository.restoreSession();
      if (user != null) {
        state = AuthAuthenticated(user: user);
      } else {
        state = const AuthUnauthenticated();
      }
    } on ApiException catch (error) {
      state = AuthUnauthenticated(errorMessage: error.message);
    } on Object {
      state = const AuthUnauthenticated(
        errorMessage: 'Oturum kontrol edilirken bir hata oluştu.',
      );
    }
  }

  Future<void> login({
    required String username,
    required String password,
  }) async {
    state = const AuthUnauthenticated(isSubmitting: true);
    try {
      final user = await _repository.login(
        username: username,
        password: password,
      );
      state = AuthAuthenticated(user: user);
    } on ApiException catch (error) {
      state = AuthUnauthenticated(errorMessage: error.message);
    } on Object {
      state = const AuthUnauthenticated(
        errorMessage: 'Giriş sırasında beklenmeyen bir hata oluştu.',
      );
    }
  }

  Future<void> logout() async {
    final currentState = state;
    if (currentState is AuthAuthenticated) {
      state = AuthAuthenticated(user: currentState.user, isLoggingOut: true);
    }
    try {
      await _repository.logout();
    } on Object {
      // Yerel tokenlar temizlendiği için oturumu yine de sonlandırıyoruz.
    } finally {
      state = const AuthUnauthenticated();
    }
  }
}

final authControllerProvider = NotifierProvider<AuthController, AuthState>(
  AuthController.new,
);
