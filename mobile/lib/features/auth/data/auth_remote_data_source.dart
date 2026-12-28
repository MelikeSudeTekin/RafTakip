import 'package:dio/dio.dart';

import 'package:raftakip_mobile/core/error/api_exception.dart';
import 'package:raftakip_mobile/features/auth/domain/auth_models.dart';

class AuthRemoteDataSource {
  AuthRemoteDataSource(this._dio);

  final Dio _dio;

  Future<LoginResult> login({
    required String username,
    required String password,
  }) async {
    try {
      final response = await _dio.post<Map<String, dynamic>>(
        '/auth/login/',
        data: {'username': username, 'password': password},
      );
      final data = response.data ?? <String, dynamic>{};
      final access = data['access'] as String?;
      final refresh = data['refresh'] as String?;
      final userJson = data['user'];

      if (access == null ||
          access.isEmpty ||
          refresh == null ||
          refresh.isEmpty ||
          userJson is! Map<String, dynamic>) {
        throw const ApiException(
          message: 'Sunucudan eksik oturum bilgisi alındı.',
        );
      }

      return LoginResult(
        tokens: AuthTokens(access: access, refresh: refresh),
        user: AuthUser.fromJson(userJson),
      );
    } on DioException catch (error) {
      throw ApiException.fromDioException(error);
    }
  }

  Future<AuthUser> fetchMe() async {
    try {
      final response = await _dio.get<Map<String, dynamic>>('/auth/me/');
      final data = response.data;
      if (data == null) {
        throw const ApiException(message: 'Kullanıcı profili alınamadı.');
      }
      return AuthUser.fromJson(data);
    } on DioException catch (error) {
      throw ApiException.fromDioException(error);
    }
  }

  Future<void> logout({required String refreshToken}) async {
    try {
      await _dio.post<void>('/auth/logout/', data: {'refresh': refreshToken});
    } on DioException catch (error) {
      throw ApiException.fromDioException(error);
    }
  }
}
