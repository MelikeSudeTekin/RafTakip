import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'package:raftakip_mobile/core/network/dio_client.dart';
import 'package:raftakip_mobile/features/scanner/data/scanner_remote_data_source.dart';
import 'package:raftakip_mobile/features/scanner/domain/scanner_models.dart';
import 'package:raftakip_mobile/features/scanner/domain/scanner_repository.dart';

final scannerRemoteDataSourceProvider = Provider<ScannerRemoteDataSource>((ref) {
  return ScannerRemoteDataSource(ref.watch(dioProvider));
});

final scannerRepositoryProvider = Provider<ScannerRepository>((ref) {
  return ScannerRepositoryImpl(ref.watch(scannerRemoteDataSourceProvider));
});

class ScannerRepositoryImpl implements ScannerRepository {
  ScannerRepositoryImpl(this._remoteDataSource);

  final ScannerRemoteDataSource _remoteDataSource;

  @override
  Future<ProductScanResult> lookupByBarcode(String barcode) async {
    final product = await _remoteDataSource.lookupProductByBarcode(barcode);
    final lots = await _remoteDataSource.fetchProductLots(product.id);
    return ProductScanResult(product: product, lots: lots);
  }

  @override
  Future<LotBatchSummary> intakeLot(LotIntakeRequest request) {
    return _remoteDataSource.intakeLot(request);
  }

  @override
  Future<FefoOutResult> fefoStockOut(FefoOutRequest request) {
    return _remoteDataSource.fefoStockOut(request);
  }

  @override
  Future<LotBatchSummary> adjustLot(LotAdjustRequest request) {
    return _remoteDataSource.adjustLot(request);
  }
}
