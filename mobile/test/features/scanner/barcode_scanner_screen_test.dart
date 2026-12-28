import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mobile_scanner/mobile_scanner.dart';

import 'package:raftakip_mobile/core/error/api_exception.dart';
import 'package:raftakip_mobile/features/auth/domain/auth_models.dart';
import 'package:raftakip_mobile/features/scanner/data/scanner_repository_impl.dart';
import 'package:raftakip_mobile/features/scanner/domain/scanner_models.dart';
import 'package:raftakip_mobile/features/scanner/domain/scanner_repository.dart';
import 'package:raftakip_mobile/features/scanner/presentation/barcode_scanner_screen.dart';

class _WidgetFakeScannerRepository implements ScannerRepository {
  ProductScanResult? lookupResult;
  Object? lookupError;

  @override
  Future<ProductScanResult> lookupByBarcode(String barcode) async {
    if (lookupError != null) throw lookupError!;
    return lookupResult!;
  }

  @override
  Future<LotBatchSummary> intakeLot(LotIntakeRequest request) {
    throw UnimplementedError();
  }

  @override
  Future<FefoOutResult> fefoStockOut(FefoOutRequest request) {
    throw UnimplementedError();
  }

  @override
  Future<LotBatchSummary> adjustLot(LotAdjustRequest request) {
    throw UnimplementedError();
  }
}

const _staffUser = AuthUser(
  id: 1,
  username: 'personel1',
  email: '',
  firstName: 'Ali',
  lastName: 'Kaya',
  role: 'STAFF',
  store: StoreSummary(
    id: 1,
    code: 'IST-01',
    name: 'Merkez Şube',
    timezone: 'Europe/Istanbul',
    warningDays: 7,
    criticalDays: 3,
    isActive: true,
  ),
  isActive: true,
);

void main() {
  testWidgets('renders Turkish camera permission denied fallback view', (
    WidgetTester tester,
  ) async {
    var retried = false;
    await tester.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: ScannerCameraErrorView(
            errorCode: MobileScannerErrorCode.permissionDenied,
            onRetry: () {
              retried = true;
            },
          ),
        ),
      ),
    );

    expect(find.text('Kamera İzni Gerekli'), findsOneWidget);
    await tester.tap(find.text('Kamerayı Tekrar Dene'));
    await tester.pump();
    expect(retried, isTrue);
  });

  testWidgets('shows network error banner and navigates when product is found', (
    WidgetTester tester,
  ) async {
    final fakeRepo = _WidgetFakeScannerRepository()
      ..lookupError = const ApiException(
        message: 'Sunucuya bağlanılamadı. Ağ bağlantınızı kontrol edin.',
      );

    await tester.pumpWidget(
      ProviderScope(
        overrides: [
          scannerRepositoryProvider.overrideWithValue(fakeRepo),
        ],
        child: MaterialApp(
          home: BarcodeScannerScreen(
            user: _staffUser,
            cameraBuilder: (context, onBarcodeDetected) {
              return Center(
                child: ElevatedButton(
                  onPressed: () => onBarcodeDetected('8690000000012'),
                  child: const Text('Simüle Tara'),
                ),
              );
            },
          ),
        ),
      ),
    );

    await tester.tap(find.text('Simüle Tara'));
    await tester.pumpAndSettle();

    expect(find.text('Ağ Bağlantısı Yok'), findsOneWidget);
    expect(find.text('Tekrar Dene'), findsOneWidget);

    fakeRepo.lookupError = null;
    fakeRepo.lookupResult = ProductScanResult(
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
          id: 10,
          storeId: 1,
          productId: 1,
          productName: 'Tam Yağlı Süt 1L',
          barcode: '8690000000012',
          unit: 'adet',
          lotNumber: 'LOT-01',
          expirationDate: DateTime.now().add(const Duration(days: 2)),
          initialQuantity: 10,
          remainingQuantity: 5,
          status: 'ACTIVE',
        ),
      ],
    );

    await tester.tap(find.text('Tekrar Dene'));
    await tester.pumpAndSettle();

    expect(find.text('Ürün ve LOT İşlemleri'), findsOneWidget);
    expect(find.text('Tam Yağlı Süt 1L'), findsOneWidget);
    expect(find.text('Kritik'), findsOneWidget);
    expect(find.text('Fire / Düzelt'), findsNothing);
  });
}
