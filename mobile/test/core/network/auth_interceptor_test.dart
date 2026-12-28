import 'dart:convert';
import 'dart:typed_data';

import 'package:dio/dio.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:raftakip_mobile/core/network/auth_interceptor.dart';

import '../../helpers/fake_token_storage.dart';

typedef AdapterHandler = ResponseBody Function(RequestOptions options);

class _FakeHttpClientAdapter implements HttpClientAdapter {
  _FakeHttpClientAdapter(this._handler);

  final AdapterHandler _handler;

  @override
  Future<ResponseBody> fetch(
    RequestOptions options,
    Stream<Uint8List>? requestStream,
    Future<void>? cancelFuture,
  ) async {
    return _handler(options);
  }

  @override
  void close({bool force = false}) {}
}

ResponseBody _jsonResponse(Map<String, dynamic> body, int statusCode) {
  return ResponseBody.fromString(
    jsonEncode(body),
    statusCode,
    headers: {
      Headers.contentTypeHeader: ['application/json'],
    },
  );
}

void main() {
  test(
    'attaches bearer token on protected routes and refreshes on 401',
    () async {
      final storage = FakeTokenStorage()
        ..accessToken = 'expired-access'
        ..refreshToken = 'old-refresh';

      final dio = Dio(BaseOptions(baseUrl: 'https://example.com/api/v1'));
      final refreshDio = Dio(
        BaseOptions(baseUrl: 'https://example.com/api/v1'),
      );

      var meAttempts = 0;
      dio.httpClientAdapter = _FakeHttpClientAdapter((options) {
        if (options.path == '/auth/me/') {
          meAttempts += 1;
          if (options.headers['Authorization'] == 'Bearer expired-access') {
            return _jsonResponse({'detail': 'Token expired'}, 401);
          }
          if (options.headers['Authorization'] == 'Bearer fresh-access') {
            return _jsonResponse({'id': 1, 'username': 'staff1'}, 200);
          }
        }
        return _jsonResponse({'detail': 'Unexpected'}, 500);
      });

      refreshDio.httpClientAdapter = _FakeHttpClientAdapter((options) {
        expect(options.path, '/auth/refresh/');
        expect(options.data, {'refresh': 'old-refresh'});
        return _jsonResponse({
          'access': 'fresh-access',
          'refresh': 'new-refresh',
        }, 200);
      });

      var expiredCalled = false;
      dio.interceptors.add(
        AuthInterceptor(
          dio: dio,
          tokenStorage: storage,
          refreshDio: refreshDio,
          onSessionExpired: () {
            expiredCalled = true;
          },
        ),
      );

      final response = await dio.get<Map<String, dynamic>>('/auth/me/');

      expect(response.statusCode, 200);
      expect(response.data?['username'], 'staff1');
      expect(meAttempts, 2);
      expect(storage.accessToken, 'fresh-access');
      expect(storage.refreshToken, 'new-refresh');
      expect(expiredCalled, isFalse);
    },
  );

  test(
    'clears tokens and triggers session expiry when refresh fails',
    () async {
      final storage = FakeTokenStorage()
        ..accessToken = 'expired-access'
        ..refreshToken = 'invalid-refresh';

      final dio = Dio(BaseOptions(baseUrl: 'https://example.com/api/v1'));
      final refreshDio = Dio(
        BaseOptions(baseUrl: 'https://example.com/api/v1'),
      );

      dio.httpClientAdapter = _FakeHttpClientAdapter((options) {
        return _jsonResponse({'detail': 'Unauthorized'}, 401);
      });

      refreshDio.httpClientAdapter = _FakeHttpClientAdapter((options) {
        return _jsonResponse({'detail': 'Token blacklisted'}, 401);
      });

      var expiredCalled = false;
      dio.interceptors.add(
        AuthInterceptor(
          dio: dio,
          tokenStorage: storage,
          refreshDio: refreshDio,
          onSessionExpired: () {
            expiredCalled = true;
          },
        ),
      );

      await expectLater(
        dio.get<Map<String, dynamic>>('/auth/me/'),
        throwsA(isA<DioException>()),
      );

      expect(storage.accessToken, isNull);
      expect(storage.refreshToken, isNull);
      expect(storage.clearCalls, 1);
      expect(expiredCalled, isTrue);
    },
  );
}
