import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'package:raftakip_mobile/core/config/app_config.dart';
import 'package:raftakip_mobile/core/network/auth_interceptor.dart';
import 'package:raftakip_mobile/core/storage/token_storage.dart';

final sessionExpiredSignalProvider =
    NotifierProvider<SessionExpiredSignal, int>(SessionExpiredSignal.new);

class SessionExpiredSignal extends Notifier<int> {
  @override
  int build() => 0;

  void notifyExpired() {
    state = state + 1;
  }
}

BaseOptions createBaseDioOptions({String? baseUrl}) {
  return BaseOptions(
    baseUrl: baseUrl ?? AppConfig.apiBaseUrl,
    connectTimeout: AppConfig.connectTimeout,
    receiveTimeout: AppConfig.receiveTimeout,
    headers: const {
      'Accept': 'application/json',
      'Content-Type': 'application/json',
    },
  );
}

final dioProvider = Provider<Dio>((ref) {
  final tokenStorage = ref.watch(tokenStorageProvider);
  final baseOptions = createBaseDioOptions();

  final dio = Dio(baseOptions);
  final refreshDio = Dio(baseOptions);

  dio.interceptors.add(
    AuthInterceptor(
      dio: dio,
      tokenStorage: tokenStorage,
      refreshDio: refreshDio,
      onSessionExpired: () {
        ref.read(sessionExpiredSignalProvider.notifier).notifyExpired();
      },
    ),
  );

  return dio;
});
