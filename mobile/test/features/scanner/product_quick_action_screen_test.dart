import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:raftakip_mobile/features/auth/domain/auth_models.dart';
import 'package:raftakip_mobile/features/scanner/data/scanner_repository_impl.dart';
import 'package:raftakip_mobile/features/scanner/domain/scanner_models.dart';
import 'package:raftakip_mobile/features/scanner/domain/scanner_repository.dart';
import 'package:raftakip_mobile/features/scanner/presentation/product_quick_action_screen.dart';
import 'package:raftakip_mobile/features/scanner/presentation/scanner_controller.dart';

class _ActionFakeScannerRepository implements ScannerRepository {
  ProductScanResult currentResult = _buildResult(remaining: 10);
  LotIntakeRequest? lastIntakeRequest;
  FefoOutRequest? lastFefoOutRequest;
  LotAdjustRequest? lastAdjustRequest;

  @override
  Future<ProductScanResult> lookupByBarcode(String barcode) async =>
      currentResult;

  @override
  Future<LotBatchSummary> intakeLot(LotIntakeRequest request) async {
    lastIntakeRequest = request;
    final newLot = LotBatchSummary(
      id: 22,
      storeId: 1,
      productId: request.productId,
      productName: 'Tam Yağlı Süt 1L',
      barcode: '8690000000012',
      unit: 'adet',
      lotNumber: request.lotNumber,
      expirationDate: request.expirationDate,
      initialQuantity: request.quantity,
      remainingQuantity: request.quantity,
      status: 'ACTIVE',
    );
    currentResult = ProductScanResult(
      product: currentResult.product,
      lots: [...currentResult.lots, newLot],
    );
    return newLot;
  }

  @override
  Future<FefoOutResult> fefoStockOut(FefoOutRequest request) async {
    lastFefoOutRequest = request;
    currentResult = _buildResult(remaining: 10 - request.quantity);
    return FefoOutResult(totalDeducted: request.quantity);
  }

  @override
  Future<LotBatchSummary> adjustLot(LotAdjustRequest request) async {
    lastAdjustRequest = request;
    currentResult = _buildResult(remaining: 8);
    return currentResult.lots.first;
  }
}

ProductScanResult _buildResult({required int remaining, bool emptyLots = false}) {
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
    lots: emptyLots
        ? const []
        : [
            LotBatchSummary(
              id: 10,
              storeId: 1,
              productId: 1,
              productName: 'Tam Yağlı Süt 1L',
              barcode: '8690000000012',
              unit: 'adet',
              lotNumber: 'LOT-01',
              expirationDate: DateTime.now().add(const Duration(days: 5)),
              initialQuantity: 10,
              remainingQuantity: remaining,
              status: remaining > 0 ? 'ACTIVE' : 'DEPLETED',
            ),
          ],
  );
}

const _managerUser = AuthUser(
  id: 2,
  username: 'mudur1',
  email: '',
  firstName: 'Ayşe',
  lastName: 'Demir',
  role: 'MANAGER',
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

Future<ProviderContainer> _pumpProductScreen(
  WidgetTester tester, {
  required _ActionFakeScannerRepository repo,
  AuthUser user = _managerUser,
}) async {
  final container = ProviderContainer(
    overrides: [
      scannerRepositoryProvider.overrideWithValue(repo),
    ],
  );
  addTearDown(container.dispose);

  await container
      .read(scannerControllerProvider.notifier)
      .lookupBarcode('8690000000012');

  await tester.pumpWidget(
    UncontrolledProviderScope(
      container: container,
      child: MaterialApp(
        home: ProductQuickActionScreen(user: user),
      ),
    ),
  );
  await tester.pumpAndSettle();
  return container;
}

void main() {
  testWidgets('renders empty LOT state when product has no lots', (
    WidgetTester tester,
  ) async {
    final repo = _ActionFakeScannerRepository()
      ..currentResult = _buildResult(remaining: 0, emptyLots: true);

    await _pumpProductScreen(tester, repo: repo);

    expect(
      find.text(
        'Bu ürün için kayıtlı LOT bulunmuyor. Yeni LOT ile mal kabul yapabilirsiniz.',
      ),
      findsOneWidget,
    );
  });

  testWidgets('executes FEFO stock out and shows confirmation feedback', (
    WidgetTester tester,
  ) async {
    final repo = _ActionFakeScannerRepository();
    await _pumpProductScreen(tester, repo: repo);

    await tester.tap(find.text('FEFO Çıkış'));
    await tester.pumpAndSettle();

    await tester.enterText(
      find.widgetWithText(TextFormField, 'Çıkış Miktarı'),
      '3',
    );
    await tester.tap(find.text('Çıkışı Onayla'));
    await tester.pumpAndSettle();

    expect(repo.lastFefoOutRequest?.quantity, 3);
    expect(find.textContaining('FEFO stok çıkışı tamamlandı'), findsOneWidget);
  });

  testWidgets('executes new LOT intake and refreshes list', (
    WidgetTester tester,
  ) async {
    final repo = _ActionFakeScannerRepository();
    await _pumpProductScreen(tester, repo: repo);

    await tester.tap(find.text('Yeni LOT'));
    await tester.pumpAndSettle();

    await tester.enterText(
      find.widgetWithText(TextFormField, 'LOT Numarası'),
      'LOT-2026-NEW',
    );
    await tester.enterText(
      find.widgetWithText(TextFormField, 'Miktar (adet)'),
      '12',
    );
    await tester.tap(find.text('Mal Kabulü Kaydet'));
    await tester.pumpAndSettle();

    expect(repo.lastIntakeRequest?.lotNumber, 'LOT-2026-NEW');
    expect(repo.lastIntakeRequest?.quantity, 12);
    expect(find.text('LOT: LOT-2026-NEW'), findsOneWidget);
  });

  testWidgets('allows MANAGER to submit Fire / Düzelt with mandatory reason', (
    WidgetTester tester,
  ) async {
    final repo = _ActionFakeScannerRepository();
    await _pumpProductScreen(tester, repo: repo, user: _managerUser);

    await tester.tap(find.text('Fire / Düzelt'));
    await tester.pumpAndSettle();

    await tester.tap(find.text('Onayla'));
    await tester.pump();
    expect(find.text('Gerekçe zorunludur.'), findsOneWidget);

    await tester.enterText(
      find.widgetWithText(TextFormField, 'Miktar (Kalan: 10)'),
      '2',
    );
    await tester.enterText(
      find.widgetWithText(TextFormField, 'Gerekçe (Zorunlu)'),
      'Ambalaj hasarlı',
    );
    await tester.tap(find.text('Onayla'));
    await tester.pumpAndSettle();

    expect(repo.lastAdjustRequest?.quantity, 2);
    expect(repo.lastAdjustRequest?.reason, 'Ambalaj hasarlı');
    expect(find.textContaining('Fire / Karantina kaydedildi'), findsOneWidget);
  });
}
