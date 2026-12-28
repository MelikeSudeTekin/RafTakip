import 'package:raftakip_mobile/features/scanner/domain/scanner_models.dart';

abstract interface class ScannerRepository {
  Future<ProductScanResult> lookupByBarcode(String barcode);

  Future<LotBatchSummary> intakeLot(LotIntakeRequest request);

  Future<FefoOutResult> fefoStockOut(FefoOutRequest request);

  Future<LotBatchSummary> adjustLot(LotAdjustRequest request);
}
