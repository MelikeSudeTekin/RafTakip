import 'package:dio/dio.dart';

import 'package:raftakip_mobile/core/error/api_exception.dart';
import 'package:raftakip_mobile/features/scanner/domain/scanner_models.dart';

class ScannerRemoteDataSource {
  ScannerRemoteDataSource(this._dio);

  final Dio _dio;

  Future<ProductSummary> lookupProductByBarcode(String barcode) async {
    try {
      final response = await _dio.get<Map<String, dynamic>>(
        '/catalog/products/lookup/',
        queryParameters: {'barcode': barcode.trim()},
      );
      final data = response.data;
      if (data == null) {
        throw const ApiException(
          message: 'Ürün bilgisi alınamadı.',
          statusCode: 404,
        );
      }
      return ProductSummary.fromJson(data);
    } on DioException catch (error) {
      final exception = ApiException.fromDioException(error);
      if (exception.statusCode == 404 &&
          exception.message == 'Beklenmeyen bir ağ hatası oluştu.') {
        throw const ApiException(
          message: 'Bu barkoda ait aktif ürün bulunamadı.',
          statusCode: 404,
        );
      }
      throw exception;
    }
  }

  Future<List<LotBatchSummary>> fetchProductLots(int productId) async {
    try {
      final response = await _dio.get<dynamic>(
        '/inventory/lots/',
        queryParameters: {'product': productId},
      );
      final data = response.data;
      final List<dynamic> rawItems;
      if (data is Map<String, dynamic> && data['results'] is List<dynamic>) {
        rawItems = data['results'] as List<dynamic>;
      } else if (data is List<dynamic>) {
        rawItems = data;
      } else {
        rawItems = const [];
      }

      return rawItems
          .whereType<Map<String, dynamic>>()
          .map(LotBatchSummary.fromJson)
          .toList(growable: false);
    } on DioException catch (error) {
      throw ApiException.fromDioException(error);
    }
  }

  Future<LotBatchSummary> intakeLot(LotIntakeRequest request) async {
    try {
      final response = await _dio.post<Map<String, dynamic>>(
        '/inventory/lots/intake/',
        data: request.toJson(),
      );
      final lotJson = response.data?['lot'];
      if (lotJson is! Map<String, dynamic>) {
        throw const ApiException(
          message: 'Mal kabul yanıtı beklenmeyen biçimde geldi.',
        );
      }
      return LotBatchSummary.fromJson(lotJson);
    } on DioException catch (error) {
      throw ApiException.fromDioException(error);
    }
  }

  Future<FefoOutResult> fefoStockOut(FefoOutRequest request) async {
    try {
      final response = await _dio.post<Map<String, dynamic>>(
        '/inventory/fefo-out/',
        data: request.toJson(),
      );
      final totalDeducted =
          (response.data?['total_deducted'] as num?)?.toInt() ?? request.quantity;
      return FefoOutResult(totalDeducted: totalDeducted);
    } on DioException catch (error) {
      throw ApiException.fromDioException(error);
    }
  }

  Future<LotBatchSummary> adjustLot(LotAdjustRequest request) async {
    try {
      final response = await _dio.post<Map<String, dynamic>>(
        '/inventory/lots/${request.lotId}/adjust/',
        data: request.toJson(),
      );
      final lotJson = response.data?['lot'];
      if (lotJson is! Map<String, dynamic>) {
        throw const ApiException(
          message: 'LOT düzeltme yanıtı beklenmeyen biçimde geldi.',
        );
      }
      return LotBatchSummary.fromJson(lotJson);
    } on DioException catch (error) {
      throw ApiException.fromDioException(error);
    }
  }
}
