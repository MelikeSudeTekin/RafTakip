import 'dart:async';

import 'package:dio/dio.dart';

import 'package:raftakip_mobile/core/storage/token_storage.dart';

typedef SessionExpiredCallback = FutureOr<void> Function();

class AuthInterceptor extends Interceptor {
  AuthInterceptor({
    required this._dio,
    required this._tokenStorage,
    required this._refreshDio,
    this.onSessionExpired,
  });

  final Dio _dio;
  final TokenStorage _tokenStorage;
  final Dio _refreshDio;
  final SessionExpiredCallback? onSessionExpired;

  Completer<String?>? _refreshCompleter;

  static const _retriedKey = '_auth_retried';

  bool _isPublicAuthPath(String path) {
    return path.endsWith('/auth/login/') || path.endsWith('/auth/refresh/');
  }

  @override
  Future<void> onRequest(
    RequestOptions options,
    RequestInterceptorHandler handler,
  ) async {
    if (!_isPublicAuthPath(options.path)) {
      final accessToken = await _tokenStorage.readAccessToken();
      if (accessToken != null && accessToken.isNotEmpty) {
        options.headers['Authorization'] = 'Bearer $accessToken';
      }
    }
    handler.next(options);
  }

  @override
  Future<void> onError(
    DioException err,
    ErrorInterceptorHandler handler,
  ) async {
    final response = err.response;
    final requestOptions = err.requestOptions;

    final shouldAttemptRefresh =
        response?.statusCode == 401 &&
        !_isPublicAuthPath(requestOptions.path) &&
        requestOptions.extra[_retriedKey] != true;

    if (!shouldAttemptRefresh) {
      handler.next(err);
      return;
    }

    final newAccessToken = await _refreshAccessToken();
    if (newAccessToken == null || newAccessToken.isEmpty) {
      handler.next(err);
      return;
    }

    final retryOptions = requestOptions.copyWith(
      headers: {
        ...requestOptions.headers,
        'Authorization': 'Bearer $newAccessToken',
      },
      extra: {...requestOptions.extra, _retriedKey: true},
    );

    try {
      final retryResponse = await _dio.fetch<dynamic>(retryOptions);
      handler.resolve(retryResponse);
    } on DioException catch (retryError) {
      handler.next(retryError);
    }
  }

  Future<String?> _refreshAccessToken() async {
    final existingCompleter = _refreshCompleter;
    if (existingCompleter != null) {
      return existingCompleter.future;
    }

    final completer = Completer<String?>();
    _refreshCompleter = completer;

    try {
      final refreshToken = await _tokenStorage.readRefreshToken();
      if (refreshToken == null || refreshToken.isEmpty) {
        await _handleExpiredSession();
        completer.complete(null);
        return null;
      }

      final response = await _refreshDio.post<Map<String, dynamic>>(
        '/auth/refresh/',
        data: {'refresh': refreshToken},
      );

      final data = response.data;
      final newAccess = data?['access'] as String?;
      final rotatedRefresh = (data?['refresh'] as String?) ?? refreshToken;

      if (newAccess == null || newAccess.isEmpty) {
        await _handleExpiredSession();
        completer.complete(null);
        return null;
      }

      await _tokenStorage.saveTokens(
        accessToken: newAccess,
        refreshToken: rotatedRefresh,
      );
      completer.complete(newAccess);
      return newAccess;
    } on Object {
      await _handleExpiredSession();
      completer.complete(null);
      return null;
    } finally {
      _refreshCompleter = null;
    }
  }

  Future<void> _handleExpiredSession() async {
    await _tokenStorage.clearTokens();
    await onSessionExpired?.call();
  }
}
