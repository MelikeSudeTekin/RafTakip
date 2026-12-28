import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:raftakip_mobile/core/error/api_exception.dart';
import 'package:raftakip_mobile/features/scanner/data/scanner_repository_impl.dart';
import 'package:raftakip_mobile/features/scanner/domain/scanner_models.dart';
import 'package:raftakip_mobile/features/scanner/domain/scanner_repository.dart';
import 'package:raftakip_mobile/features/scanner/presentation/scanner_controller.dart';

class _FakeScannerRepository implements ScannerRepository {
  ProductScanResult? lookupResult;
  Object? lookupError;
  LotBatchSummary? intakeResult;
  Object? intakeError;
  FefoOutResult? fefoOutResult;
  LotBatchSummary? adjustResult;

  @override
  Future<ProductScanResult> lookupByBarcode(String barcode) async {
    if (lookupError != null) throw lookupError!;
    return lookupResult!;
  }

  @override
  Future<LotBatchSummary> intakeLot(LotIntakeRequest request) async {
    if (intakeError != null) throw intakeError!;
    return intakeResult!;
  }

  @override
  Future<FefoOutResult> fefoStockOut(FefoOutRequest request) async {
    return fefoOutResult!;
  }

  @override
  Future<LotBatchSummary> adjustLot(LotAdjustRequest request) async {
    return adjustResult!;
  }
}

ProductScanResult _sampleScanResult({int remaining = 10}) {
  return ProductScanResult(
    product: const ProductSummary(
      id: 1,
      storeId: 1,
      categoryId: 2,
      categoryName: 'Süt Ürünleri',
      barcode: '8690000000012',
      name: 'Tam Yağlı Süt 1L',
      sku: 'SUT-001',
      unit: 'adet',
      isActive: true,
    ),
    lots: [
      LotBatchSummary(
        id: 11,
        storeId: 1,
        productId: 1,
        productName: 'Tam Yağlı Süt 1L',
        barcode: '8690000000012',
        unit: 'adet',
        lotNumber: 'LOT-A1',
        expirationDate: DateTime(2026, 12, 25),
        initialQuantity: 10,
        remainingQuantity: remaining,
        status: remaining > 0 ? 'ACTIVE' : 'DEPLETED',
      ),
    ],
  );
}

void main() {
  test('lookupBarcode sets ScannerFound on success', () async {
    final fakeRepo = _FakeScannerRepository()
      ..lookupResult = _sampleScanResult();

    final container = ProviderContainer(
      overrides: [
        scannerRepositoryProvider.overrideWithValue(fakeRepo),
      ],
    );
    addTearDown(container.dispose);

    await container
        .read(scannerControllerProvider.notifier)
        .lookupBarcode('8690000000012');

    final state = container.read(scannerControllerProvider);
    expect(state, isA<ScannerFound>());
    expect((state as ScannerFound).result.product.name, 'Tam Yağlı Süt 1L');
  });

  test('lookupBarcode maps 404 to ScannerFailureType.notFound', () async {
    final fakeRepo = _FakeScannerRepository()
      ..lookupError = const ApiException(
        message: 'Bu barkoda ait aktif ürün bulunamadı.',
        statusCode: 404,
      );

    final container = ProviderContainer(
      overrides: [
        scannerRepositoryProvider.overrideWithValue(fakeRepo),
      ],
    );
    addTearDown(container.dispose);

    await container
        .read(scannerControllerProvider.notifier)
        .lookupBarcode('0000000000000');

    final state = container.read(scannerControllerProvider);
    expect(state, isA<ScannerError>());
    expect((state as ScannerError).failureType, ScannerFailureType.notFound);
  });

  test('lookupBarcode maps null statusCode to ScannerFailureType.network',
      () async {
    final fakeRepo = _FakeScannerRepository()
      ..lookupError = const ApiException(
        message: 'Sunucuya bağlanılamadı. Ağ bağlantınızı kontrol edin.',
      );

    final container = ProviderContainer(
      overrides: [
        scannerRepositoryProvider.overrideWithValue(fakeRepo),
      ],
    );
    addTearDown(container.dispose);

    await container
        .read(scannerControllerProvider.notifier)
        .lookupBarcode('8690000000012');

    final state = container.read(scannerControllerProvider);
    expect(state, isA<ScannerError>());
    expect((state as ScannerError).failureType, ScannerFailureType.network);
  });

  test('submitFefoOut refreshes product lots and sets success message',
      () async {
    final fakeRepo = _FakeScannerRepository()
      ..lookupResult = _sampleScanResult(remaining: 10)
      ..fefoOutResult = const FefoOutResult(totalDeducted: 3);

    final container = ProviderContainer(
      overrides: [
        scannerRepositoryProvider.overrideWithValue(fakeRepo),
      ],
    );
    addTearDown(container.dispose);

    final controller = container.read(scannerControllerProvider.notifier);
    await controller.lookupBarcode('8690000000012');

    fakeRepo.lookupResult = _sampleScanResult(remaining: 7);
    final ok = await controller.submitFefoOut(quantity: 3, reason: 'Satış');

    expect(ok, isTrue);
    final state = container.read(scannerControllerProvider) as ScannerFound;
    expect(state.result.totalAvailableQuantity, 7);
    expect(state.actionSuccessMessage, contains('-3 adet'));
  });
}
