import 'package:raftakip_mobile/features/auth/domain/auth_models.dart';

abstract interface class AuthRepository {
  Future<AuthUser> login({required String username, required String password});

  Future<AuthUser?> restoreSession();

  Future<void> logout();
}
