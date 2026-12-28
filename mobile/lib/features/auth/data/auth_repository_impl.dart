import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'package:raftakip_mobile/core/error/api_exception.dart';
import 'package:raftakip_mobile/core/network/dio_client.dart';
import 'package:raftakip_mobile/core/storage/token_storage.dart';
import 'package:raftakip_mobile/features/auth/data/auth_remote_data_source.dart';
import 'package:raftakip_mobile/features/auth/domain/auth_models.dart';
import 'package:raftakip_mobile/features/auth/domain/auth_repository.dart';

class AuthRepositoryImpl implements AuthRepository {
  AuthRepositoryImpl({
    required this._remoteDataSource,
    required this._tokenStorage,
  });

  final AuthRemoteDataSource _remoteDataSource;
  final TokenStorage _tokenStorage;

  @override
  Future<AuthUser> login({
    required String username,
    required String password,
  }) async {
    final result = await _remoteDataSource.login(
      username: username.trim(),
      password: password,
    );
    await _tokenStorage.saveTokens(
      accessToken: result.tokens.access,
      refreshToken: result.tokens.refresh,
    );
    return result.user;
  }

  @override
  Future<AuthUser?> restoreSession() async {
    final accessToken = await _tokenStorage.readAccessToken();
    final refreshToken = await _tokenStorage.readRefreshToken();

    if ((accessToken == null || accessToken.isEmpty) &&
        (refreshToken == null || refreshToken.isEmpty)) {
      return null;
    }

    try {
      return await _remoteDataSource.fetchMe();
    } on ApiException catch (error) {
      if (error.statusCode == 401 || error.statusCode == 403) {
        await _tokenStorage.clearTokens();
      }
      rethrow;
    }
  }

  @override
  Future<void> logout() async {
    final refreshToken = await _tokenStorage.readRefreshToken();
    try {
      if (refreshToken != null && refreshToken.isNotEmpty) {
        await _remoteDataSource.logout(refreshToken: refreshToken);
      }
    } finally {
      await _tokenStorage.clearTokens();
    }
  }
}

final authRemoteDataSourceProvider = Provider<AuthRemoteDataSource>((ref) {
  return AuthRemoteDataSource(ref.watch(dioProvider));
});

final authRepositoryProvider = Provider<AuthRepository>((ref) {
  return AuthRepositoryImpl(
    remoteDataSource: ref.watch(authRemoteDataSourceProvider),
    tokenStorage: ref.watch(tokenStorageProvider),
  );
});
