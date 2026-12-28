import 'package:dio/dio.dart';

class ApiException implements Exception {
  const ApiException({
    required this.message,
    this.statusCode,
    this.fieldErrors = const {},
  });

  final String message;
  final int? statusCode;
  final Map<String, String> fieldErrors;

  factory ApiException.fromDioException(DioException error) {
    final statusCode = error.response?.statusCode;
    final data = error.response?.data;

    if (error.type == DioExceptionType.connectionTimeout ||
        error.type == DioExceptionType.sendTimeout ||
        error.type == DioExceptionType.receiveTimeout) {
      return const ApiException(
        message:
            'Sunucu yanıt vermedi. Bağlantınızı kontrol edip tekrar deneyin.',
      );
    }

    if (error.type == DioExceptionType.connectionError) {
      return const ApiException(
        message: 'Sunucuya bağlanılamadı. Ağ bağlantınızı kontrol edin.',
      );
    }

    if (data is Map<String, dynamic>) {
      final fieldErrors = <String, String>{};
      String? detailMessage;

      for (final entry in data.entries) {
        if (entry.key == 'detail' && entry.value is String) {
          detailMessage = entry.value as String;
        } else if (entry.value is List && (entry.value as List).isNotEmpty) {
          fieldErrors[entry.key] = (entry.value as List).first.toString();
        } else if (entry.value is String) {
          fieldErrors[entry.key] = entry.value as String;
        }
      }

      if (detailMessage != null && detailMessage.isNotEmpty) {
        return ApiException(
          message: detailMessage,
          statusCode: statusCode,
          fieldErrors: fieldErrors,
        );
      }

      if (fieldErrors.isNotEmpty) {
        return ApiException(
          message: fieldErrors.values.first,
          statusCode: statusCode,
          fieldErrors: fieldErrors,
        );
      }
    }

    return switch (statusCode) {
      400 => const ApiException(
        message: 'Gönderilen bilgiler geçersiz. Alanları kontrol edin.',
        statusCode: 400,
      ),
      401 => const ApiException(
        message: 'Kullanıcı adı veya parola hatalı.',
        statusCode: 401,
      ),
      403 => const ApiException(
        message: 'Bu işlem için yetkiniz bulunmuyor.',
        statusCode: 403,
      ),
      429 => const ApiException(
        message: 'Çok fazla deneme yapıldı. Lütfen biraz bekleyin.',
        statusCode: 429,
      ),
      _ when statusCode != null && statusCode >= 500 => ApiException(
        message: 'Sunucu hatası oluştu. Lütfen tekrar deneyin.',
        statusCode: statusCode,
      ),
      _ => ApiException(
        message: 'Beklenmeyen bir ağ hatası oluştu.',
        statusCode: statusCode,
      ),
    };
  }

  @override
  String toString() => message;
}
