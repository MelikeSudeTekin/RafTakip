import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'package:raftakip_mobile/features/auth/domain/auth_models.dart';
import 'package:raftakip_mobile/features/scanner/domain/scanner_models.dart';
import 'package:raftakip_mobile/features/scanner/presentation/scanner_controller.dart';

class ProductQuickActionScreen extends ConsumerWidget {
  const ProductQuickActionScreen({
    super.key,
    required this.user,
  });

  final AuthUser user;

  bool get _canAdjustLots =>
      user.role == 'ADMIN' || user.role == 'MANAGER';

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final scannerState = ref.watch(scannerControllerProvider);
    final theme = Theme.of(context);

    if (scannerState is! ScannerFound) {
      return Scaffold(
        appBar: AppBar(title: const Text('Ürün Detayı')),
        body: const Center(
          child: Padding(
            padding: EdgeInsets.all(24),
            child: Text('Ürün bilgisi yüklenemedi. Lütfen tekrar barkod okutun.'),
          ),
        ),
      );
    }

    final result = scannerState.result;
    final product = result.product;
    final warningDays = user.store?.warningDays ?? 7;
    final criticalDays = user.store?.criticalDays ?? 3;
    final isBusy = scannerState.isActionInProgress;

    return Scaffold(
      appBar: AppBar(
        title: const Text('Ürün ve LOT İşlemleri'),
        actions: [
          IconButton(
            tooltip: 'Yenile',
            onPressed: isBusy
                ? null
                : () => ref
                    .read(scannerControllerProvider.notifier)
                    .refreshCurrentProduct(),
            icon: const Icon(Icons.refresh),
          ),
        ],
      ),
      body: SafeArea(
        child: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            if (scannerState.actionSuccessMessage != null)
              _ActionFeedbackBanner(
                message: scannerState.actionSuccessMessage!,
                isError: false,
              ),
            if (scannerState.actionErrorMessage != null)
              _ActionFeedbackBanner(
                message: scannerState.actionErrorMessage!,
                isError: true,
              ),
            Card(
              child: Padding(
                padding: const EdgeInsets.all(16),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      product.name,
                      style: theme.textTheme.titleLarge,
                    ),
                    const SizedBox(height: 8),
                    Text('Barkod: ${product.barcode}'),
                    if (product.categoryName.isNotEmpty)
                      Text('Kategori: ${product.categoryName}'),
                    if (product.sku.isNotEmpty) Text('SKU: ${product.sku}'),
                    const SizedBox(height: 8),
                    Text(
                      'Toplam Aktif Stok: ${result.totalAvailableQuantity} ${product.unit}',
                      style: theme.textTheme.titleMedium?.copyWith(
                        fontWeight: FontWeight.w700,
                        color: theme.colorScheme.primary,
                      ),
                    ),
                  ],
                ),
              ),
            ),
            const SizedBox(height: 16),
            Row(
              children: [
                Expanded(
                  child: FilledButton.icon(
                    onPressed: isBusy || result.totalAvailableQuantity <= 0
                        ? null
                        : () => _showFefoOutSheet(context, ref, result),
                    icon: const Icon(Icons.remove_shopping_cart_outlined),
                    label: const Text('FEFO Çıkış'),
                  ),
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: OutlinedButton.icon(
                    style: OutlinedButton.styleFrom(
                      minimumSize: const Size.fromHeight(52),
                    ),
                    onPressed: isBusy
                        ? null
                        : () => _showLotIntakeSheet(context, ref, product),
                    icon: const Icon(Icons.add_box_outlined),
                    label: const Text('Yeni LOT'),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 24),
            Text(
              'LOT Listesi (FEFO Sıralı)',
              style: theme.textTheme.titleMedium,
            ),
            const SizedBox(height: 8),
            if (result.lots.isEmpty)
              Card(
                child: Padding(
                  padding: const EdgeInsets.all(20),
                  child: Column(
                    children: [
                      Icon(
                        Icons.inventory_2_outlined,
                        size: 40,
                        color: theme.colorScheme.outline,
                      ),
                      const SizedBox(height: 8),
                      const Text(
                        'Bu ürün için kayıtlı LOT bulunmuyor. Yeni LOT ile mal kabul yapabilirsiniz.',
                        textAlign: TextAlign.center,
                      ),
                    ],
                  ),
                ),
              )
            else
              ...result.lots.map(
                (lot) => Padding(
                  padding: const EdgeInsets.only(bottom: 10),
                  child: _LotCard(
                    lot: lot,
                    warningDays: warningDays,
                    criticalDays: criticalDays,
                    canAdjust: _canAdjustLots && !isBusy,
                    onAdjustTap: () => _showLotAdjustDialog(context, ref, lot),
                  ),
                ),
              ),
          ],
        ),
      ),
    );
  }

  Future<void> _showFefoOutSheet(
    BuildContext context,
    WidgetRef ref,
    ProductScanResult result,
  ) async {
    await showModalBottomSheet<void>(
      context: context,
      isScrollControlled: true,
      builder: (_) => _FefoOutSheet(
        result: result,
        onConfirm: (quantity, reason) => ref
            .read(scannerControllerProvider.notifier)
            .submitFefoOut(quantity: quantity, reason: reason),
      ),
    );
  }

  Future<void> _showLotIntakeSheet(
    BuildContext context,
    WidgetRef ref,
    ProductSummary product,
  ) async {
    await showModalBottomSheet<void>(
      context: context,
      isScrollControlled: true,
      builder: (_) => _LotIntakeSheet(
        product: product,
        onConfirm: (lotNumber, expirationDate, quantity, reason) => ref
            .read(scannerControllerProvider.notifier)
            .submitLotIntake(
              lotNumber: lotNumber,
              expirationDate: expirationDate,
              quantity: quantity,
              reason: reason,
            ),
      ),
    );
  }

  Future<void> _showLotAdjustDialog(
    BuildContext context,
    WidgetRef ref,
    LotBatchSummary lot,
  ) async {
    await showDialog<void>(
      context: context,
      builder: (_) => _LotAdjustDialog(
        lot: lot,
        onConfirm: (movementType, quantity, reason) => ref
            .read(scannerControllerProvider.notifier)
            .submitLotAdjust(
              lotId: lot.id,
              direction: 'DECREASE',
              movementType: movementType,
              quantity: quantity,
              reason: reason,
            ),
      ),
    );
  }
}

class _FefoOutSheet extends StatefulWidget {
  const _FefoOutSheet({
    required this.result,
    required this.onConfirm,
  });

  final ProductScanResult result;
  final Future<bool> Function(int quantity, String reason) onConfirm;

  @override
  State<_FefoOutSheet> createState() => _FefoOutSheetState();
}

class _FefoOutSheetState extends State<_FefoOutSheet> {
  final _formKey = GlobalKey<FormState>();
  final _qtyController = TextEditingController(text: '1');
  final _reasonController = TextEditingController();

  @override
  void dispose() {
    _qtyController.dispose();
    _reasonController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final maxQty = widget.result.totalAvailableQuantity;
    return Padding(
      padding: EdgeInsets.only(
        left: 20,
        right: 20,
        top: 20,
        bottom: MediaQuery.of(context).viewInsets.bottom + 20,
      ),
      child: Form(
        key: _formKey,
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Text(
              'FEFO Hızlı Stok Çıkışı',
              style: Theme.of(context).textTheme.titleLarge,
            ),
            const SizedBox(height: 8),
            Text(
              'En yakın SKT\'li aktif LOT\'tan başlayarak düşüm yapılır (Maks: $maxQty ${widget.result.product.unit}).',
            ),
            const SizedBox(height: 16),
            TextFormField(
              controller: _qtyController,
              keyboardType: TextInputType.number,
              decoration: const InputDecoration(
                labelText: 'Çıkış Miktarı',
                hintText: 'Örn: 1',
              ),
              validator: (value) {
                final parsed = int.tryParse((value ?? '').trim());
                if (parsed == null || parsed <= 0) {
                  return 'Geçerli bir pozitif miktar girin.';
                }
                if (parsed > maxQty) {
                  return 'Mevcut stoktan ($maxQty) fazla çıkış yapılamaz.';
                }
                return null;
              },
            ),
            const SizedBox(height: 12),
            TextFormField(
              controller: _reasonController,
              decoration: const InputDecoration(
                labelText: 'Açıklama (Opsiyonel)',
                hintText: 'Örn: Kasa satışı / raf çıkışı',
              ),
            ),
            const SizedBox(height: 20),
            FilledButton(
              onPressed: () async {
                if (!(_formKey.currentState?.validate() ?? false)) return;
                final qty = int.parse(_qtyController.text.trim());
                final reason = _reasonController.text.trim();
                Navigator.of(context).pop();
                await widget.onConfirm(qty, reason);
              },
              child: const Text('Çıkışı Onayla'),
            ),
          ],
        ),
      ),
    );
  }
}

class _LotIntakeSheet extends StatefulWidget {
  const _LotIntakeSheet({
    required this.product,
    required this.onConfirm,
  });

  final ProductSummary product;
  final Future<bool> Function(
    String lotNumber,
    DateTime expirationDate,
    int quantity,
    String reason,
  ) onConfirm;

  @override
  State<_LotIntakeSheet> createState() => _LotIntakeSheetState();
}

class _LotIntakeSheetState extends State<_LotIntakeSheet> {
  final _formKey = GlobalKey<FormState>();
  final _lotController = TextEditingController();
  final _qtyController = TextEditingController(text: '1');
  final _reasonController = TextEditingController();
  DateTime _selectedDate = DateTime.now().add(const Duration(days: 30));

  @override
  void dispose() {
    _lotController.dispose();
    _qtyController.dispose();
    _reasonController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final formattedDate =
        '${_selectedDate.day.toString().padLeft(2, '0')}.${_selectedDate.month.toString().padLeft(2, '0')}.${_selectedDate.year}';

    return Padding(
      padding: EdgeInsets.only(
        left: 20,
        right: 20,
        top: 20,
        bottom: MediaQuery.of(context).viewInsets.bottom + 20,
      ),
      child: Form(
        key: _formKey,
        child: SingleChildScrollView(
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Text(
                'Yeni LOT Mal Kabul',
                style: Theme.of(context).textTheme.titleLarge,
              ),
              const SizedBox(height: 16),
              TextFormField(
                controller: _lotController,
                decoration: const InputDecoration(
                  labelText: 'LOT Numarası',
                  hintText: 'Örn: LOT-2026-001',
                ),
                validator: (value) {
                  if (value == null || value.trim().isEmpty) {
                    return 'LOT numarası zorunludur.';
                  }
                  return null;
                },
              ),
              const SizedBox(height: 12),
              OutlinedButton.icon(
                style: OutlinedButton.styleFrom(
                  minimumSize: const Size.fromHeight(52),
                ),
                onPressed: () async {
                  final picked = await showDatePicker(
                    context: context,
                    initialDate: _selectedDate,
                    firstDate: DateTime(2024),
                    lastDate: DateTime(2035),
                  );
                  if (picked != null && mounted) {
                    setState(() {
                      _selectedDate = picked;
                    });
                  }
                },
                icon: const Icon(Icons.calendar_today),
                label: Text('SKT: $formattedDate'),
              ),
              const SizedBox(height: 12),
              TextFormField(
                controller: _qtyController,
                keyboardType: TextInputType.number,
                decoration: InputDecoration(
                  labelText: 'Miktar (${widget.product.unit})',
                  hintText: 'Örn: 12',
                ),
                validator: (value) {
                  final parsed = int.tryParse((value ?? '').trim());
                  if (parsed == null || parsed <= 0) {
                    return 'Geçerli bir pozitif miktar girin.';
                  }
                  return null;
                },
              ),
              const SizedBox(height: 12),
              TextFormField(
                controller: _reasonController,
                decoration: const InputDecoration(
                  labelText: 'Not (Opsiyonel)',
                  hintText: 'Örn: Sabah sevkiyatı',
                ),
              ),
              const SizedBox(height: 20),
              FilledButton(
                onPressed: () async {
                  if (!(_formKey.currentState?.validate() ?? false)) return;
                  final lotNo = _lotController.text.trim();
                  final qty = int.parse(_qtyController.text.trim());
                  final reason = _reasonController.text.trim();
                  Navigator.of(context).pop();
                  await widget.onConfirm(lotNo, _selectedDate, qty, reason);
                },
                child: const Text('Mal Kabulü Kaydet'),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class _LotAdjustDialog extends StatefulWidget {
  const _LotAdjustDialog({
    required this.lot,
    required this.onConfirm,
  });

  final LotBatchSummary lot;
  final Future<bool> Function(String movementType, int quantity, String reason)
      onConfirm;

  @override
  State<_LotAdjustDialog> createState() => _LotAdjustDialogState();
}

class _LotAdjustDialogState extends State<_LotAdjustDialog> {
  final _formKey = GlobalKey<FormState>();
  final _qtyController = TextEditingController(text: '1');
  final _reasonController = TextEditingController();
  String _movementType = 'WASTE';

  @override
  void dispose() {
    _qtyController.dispose();
    _reasonController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return AlertDialog(
      title: Text('LOT İşlemi: ${widget.lot.lotNumber}'),
      content: Form(
        key: _formKey,
        child: SingleChildScrollView(
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              DropdownButtonFormField<String>(
                initialValue: _movementType,
                decoration: const InputDecoration(
                  labelText: 'İşlem Türü',
                ),
                items: const [
                  DropdownMenuItem(
                    value: 'WASTE',
                    child: Text('Fire / Karantina (Azalt)'),
                  ),
                  DropdownMenuItem(
                    value: 'ADJUSTMENT',
                    child: Text('Sayım Düzeltme (Azalt)'),
                  ),
                ],
                onChanged: (value) {
                  if (value != null) {
                    setState(() {
                      _movementType = value;
                    });
                  }
                },
              ),
              const SizedBox(height: 12),
              TextFormField(
                controller: _qtyController,
                keyboardType: TextInputType.number,
                decoration: InputDecoration(
                  labelText: 'Miktar (Kalan: ${widget.lot.remainingQuantity})',
                ),
                validator: (value) {
                  final parsed = int.tryParse((value ?? '').trim());
                  if (parsed == null || parsed <= 0) {
                    return 'Geçerli miktar girin.';
                  }
                  if (parsed > widget.lot.remainingQuantity) {
                    return 'Kalan miktardan fazla düşülemez.';
                  }
                  return null;
                },
              ),
              const SizedBox(height: 12),
              TextFormField(
                controller: _reasonController,
                decoration: const InputDecoration(
                  labelText: 'Gerekçe (Zorunlu)',
                  hintText: 'Örn: Ambalaj hasarı / SKT geçti',
                ),
                validator: (value) {
                  if (value == null || value.trim().isEmpty) {
                    return 'Gerekçe zorunludur.';
                  }
                  return null;
                },
              ),
            ],
          ),
        ),
      ),
      actions: [
        TextButton(
          onPressed: () => Navigator.of(context).pop(),
          child: const Text('Vazgeç'),
        ),
        FilledButton(
          onPressed: () async {
            if (!(_formKey.currentState?.validate() ?? false)) return;
            final qty = int.parse(_qtyController.text.trim());
            final reason = _reasonController.text.trim();
            Navigator.of(context).pop();
            await widget.onConfirm(_movementType, qty, reason);
          },
          child: const Text('Onayla'),
        ),
      ],
    );
  }
}

class _LotCard extends StatelessWidget {
  const _LotCard({
    required this.lot,
    required this.warningDays,
    required this.criticalDays,
    required this.canAdjust,
    required this.onAdjustTap,
  });

  final LotBatchSummary lot;
  final int warningDays;
  final int criticalDays;
  final bool canAdjust;
  final VoidCallback onAdjustTap;

  @override
  Widget build(BuildContext context) {
    final risk = lot.riskLevel(
      warningDays: warningDays,
      criticalDays: criticalDays,
    );
    final colorScheme = Theme.of(context).colorScheme;

    final (badgeColor, badgeTextColor, badgeIcon, badgeLabel) = switch (risk) {
      ExpiryRiskLevel.expired => (
          colorScheme.errorContainer,
          colorScheme.onErrorContainer,
          Icons.dangerous_outlined,
          'SKT Geçmiş',
        ),
      ExpiryRiskLevel.critical => (
          Colors.deepOrange.shade100,
          Colors.deepOrange.shade900,
          Icons.warning_amber_rounded,
          'Kritik',
        ),
      ExpiryRiskLevel.warning => (
          Colors.amber.shade100,
          Colors.amber.shade900,
          Icons.schedule,
          'Yaklaşan',
        ),
      ExpiryRiskLevel.safe => (
          Colors.green.shade100,
          Colors.green.shade900,
          Icons.check_circle_outline,
          'Güvenli',
        ),
    };

    return Card(
      child: Padding(
        padding: const EdgeInsets.all(14),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Expanded(
                  child: Text(
                    'LOT: ${lot.lotNumber}',
                    style: Theme.of(context).textTheme.titleSmall?.copyWith(
                          fontWeight: FontWeight.w700,
                        ),
                  ),
                ),
                Container(
                  padding: const EdgeInsets.symmetric(
                    horizontal: 10,
                    vertical: 4,
                  ),
                  decoration: BoxDecoration(
                    color: badgeColor,
                    borderRadius: BorderRadius.circular(20),
                  ),
                  child: Row(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      Icon(badgeIcon, size: 16, color: badgeTextColor),
                      const SizedBox(width: 4),
                      Text(
                        badgeLabel,
                        style: TextStyle(
                          fontSize: 12,
                          fontWeight: FontWeight.w700,
                          color: badgeTextColor,
                        ),
                      ),
                    ],
                  ),
                ),
              ],
            ),
            const SizedBox(height: 8),
            Text('SKT: ${lot.formattedExpirationDate}'),
            Text(
              'Kalan Miktar: ${lot.remainingQuantity} / ${lot.initialQuantity} ${lot.unit}',
            ),
            if (canAdjust && lot.remainingQuantity > 0) ...[
              const SizedBox(height: 8),
              Align(
                alignment: Alignment.centerRight,
                child: TextButton.icon(
                  onPressed: onAdjustTap,
                  icon: const Icon(Icons.edit_note),
                  label: const Text('Fire / Düzelt'),
                ),
              ),
            ],
          ],
        ),
      ),
    );
  }
}

class _ActionFeedbackBanner extends StatelessWidget {
  const _ActionFeedbackBanner({
    required this.message,
    required this.isError,
  });

  final String message;
  final bool isError;

  @override
  Widget build(BuildContext context) {
    final colorScheme = Theme.of(context).colorScheme;
    final backgroundColor =
        isError ? colorScheme.errorContainer : Colors.green.shade100;
    final foregroundColor =
        isError ? colorScheme.onErrorContainer : Colors.green.shade900;

    return Padding(
      padding: const EdgeInsets.only(bottom: 12),
      child: Material(
        color: backgroundColor,
        borderRadius: BorderRadius.circular(12),
        child: Padding(
          padding: const EdgeInsets.all(12),
          child: Row(
            children: [
              Icon(
                isError ? Icons.error_outline : Icons.check_circle_outline,
                color: foregroundColor,
              ),
              const SizedBox(width: 10),
              Expanded(
                child: Text(
                  message,
                  style: TextStyle(
                    color: foregroundColor,
                    fontWeight: FontWeight.w600,
                  ),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
