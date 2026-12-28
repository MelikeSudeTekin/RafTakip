import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:mobile_scanner/mobile_scanner.dart';

import 'package:raftakip_mobile/features/auth/domain/auth_models.dart';
import 'package:raftakip_mobile/features/scanner/presentation/product_quick_action_screen.dart';
import 'package:raftakip_mobile/features/scanner/presentation/scanner_controller.dart';

typedef ScannerCameraBuilder = Widget Function(
  BuildContext context,
  void Function(String barcode) onBarcodeDetected,
);

class BarcodeScannerScreen extends ConsumerStatefulWidget {
  const BarcodeScannerScreen({
    super.key,
    required this.user,
    this.cameraBuilder,
  });

  final AuthUser user;
  final ScannerCameraBuilder? cameraBuilder;

  @override
  ConsumerState<BarcodeScannerScreen> createState() =>
      _BarcodeScannerScreenState();
}

class _BarcodeScannerScreenState extends ConsumerState<BarcodeScannerScreen> {
  final TextEditingController _manualBarcodeController = TextEditingController();
  final GlobalKey<FormState> _manualFormKey = GlobalKey<FormState>();

  MobileScannerController? _cameraController;
  bool _isNavigatingToProduct = false;
  String? _lastScannedBarcode;
  DateTime? _lastScanTime;

  @override
  void initState() {
    super.initState();
    if (widget.cameraBuilder == null) {
      _cameraController = MobileScannerController(
        detectionSpeed: DetectionSpeed.normal,
        facing: CameraFacing.back,
      );
    }
    Future.microtask(
      () => ref.read(scannerControllerProvider.notifier).reset(),
    );
  }

  @override
  void dispose() {
    _manualBarcodeController.dispose();
    _cameraController?.dispose();
    super.dispose();
  }

  void _handleDetectedBarcode(String rawBarcode) {
    final normalized = rawBarcode.trim();
    if (normalized.isEmpty || _isNavigatingToProduct) return;

    final currentState = ref.read(scannerControllerProvider);
    if (currentState is ScannerLoading) return;

    final now = DateTime.now();
    if (_lastScannedBarcode == normalized &&
        _lastScanTime != null &&
        now.difference(_lastScanTime!) < const Duration(seconds: 2)) {
      return;
    }

    _lastScannedBarcode = normalized;
    _lastScanTime = now;
    _manualBarcodeController.text = normalized;
    ref.read(scannerControllerProvider.notifier).lookupBarcode(normalized);
  }

  void _submitManualBarcode() {
    if (!(_manualFormKey.currentState?.validate() ?? false)) {
      return;
    }
    final barcode = _manualBarcodeController.text.trim();
    _lastScannedBarcode = barcode;
    _lastScanTime = DateTime.now();
    ref.read(scannerControllerProvider.notifier).lookupBarcode(barcode);
  }

  Future<void> _openProductScreen() async {
    if (_isNavigatingToProduct || !mounted) return;
    _isNavigatingToProduct = true;
    await _cameraController?.stop();

    if (!mounted) return;
    await Navigator.of(context).push<void>(
      MaterialPageRoute<void>(
        builder: (_) => ProductQuickActionScreen(user: widget.user),
      ),
    );

    _isNavigatingToProduct = false;
    if (mounted) {
      ref.read(scannerControllerProvider.notifier).reset();
      _lastScannedBarcode = null;
      await _cameraController?.start();
    }
  }

  @override
  Widget build(BuildContext context) {
    ref.listen<ScannerState>(scannerControllerProvider, (previous, next) {
      if (next is ScannerFound && previous is! ScannerFound) {
        _openProductScreen();
      }
    });

    final scannerState = ref.watch(scannerControllerProvider);
    final theme = Theme.of(context);
    final colorScheme = theme.colorScheme;
    final isLoading = scannerState is ScannerLoading;

    return Scaffold(
      appBar: AppBar(
        title: const Text('Barkod Tara'),
        leading: IconButton(
          tooltip: 'Kameradan Çık',
          icon: const Icon(Icons.close),
          onPressed: () => Navigator.of(context).pop(),
        ),
        actions: [
          if (_cameraController != null) ...[
            IconButton(
              tooltip: 'Feneri Aç/Kapat',
              icon: const Icon(Icons.flash_on),
              onPressed: () => _cameraController?.toggleTorch(),
            ),
            IconButton(
              tooltip: 'Kamerayı Değiştir',
              icon: const Icon(Icons.cameraswitch),
              onPressed: () => _cameraController?.switchCamera(),
            ),
          ],
        ],
      ),
      body: SafeArea(
        child: Column(
          children: [
            Expanded(
              child: Stack(
                fit: StackFit.expand,
                children: [
                  _buildCameraArea(context),
                  Center(
                    child: IgnorePointer(
                      child: Container(
                        width: 260,
                        height: 150,
                        decoration: BoxDecoration(
                          border: Border.all(
                            color: colorScheme.primary,
                            width: 3,
                          ),
                          borderRadius: BorderRadius.circular(16),
                        ),
                      ),
                    ),
                  ),
                  if (isLoading)
                    Container(
                      color: Colors.black54,
                      child: const Center(
                        child: Column(
                          mainAxisSize: MainAxisSize.min,
                          children: [
                            CircularProgressIndicator(),
                            SizedBox(height: 12),
                            Text(
                              'Ürün sorgulanıyor...',
                              style: TextStyle(
                                color: Colors.white,
                                fontSize: 16,
                                fontWeight: FontWeight.w600,
                              ),
                            ),
                          ],
                        ),
                      ),
                    ),
                ],
              ),
            ),
            if (scannerState is ScannerError)
              _ScannerErrorBanner(
                error: scannerState,
                onRetry: scannerState.barcode.isEmpty
                    ? null
                    : () => ref
                        .read(scannerControllerProvider.notifier)
                        .lookupBarcode(scannerState.barcode),
                onDismiss: () =>
                    ref.read(scannerControllerProvider.notifier).reset(),
              ),
            Container(
              padding: const EdgeInsets.all(16),
              decoration: BoxDecoration(
                color: colorScheme.surface,
                border: Border(
                  top: BorderSide(color: colorScheme.outlineVariant),
                ),
              ),
              child: Form(
                key: _manualFormKey,
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    Text(
                      'Manuel Barkod Girişi',
                      style: theme.textTheme.titleSmall,
                    ),
                    const SizedBox(height: 8),
                    Row(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Expanded(
                          child: TextFormField(
                            controller: _manualBarcodeController,
                            enabled: !isLoading,
                            keyboardType: TextInputType.text,
                            textInputAction: TextInputAction.search,
                            onFieldSubmitted: (_) => _submitManualBarcode(),
                            decoration: const InputDecoration(
                              hintText: 'Örn: 8690000000012',
                              prefixIcon: Icon(Icons.qr_code_2),
                            ),
                            validator: (value) {
                              if (value == null || value.trim().isEmpty) {
                                return 'Barkod girin.';
                              }
                              return null;
                            },
                          ),
                        ),
                        const SizedBox(width: 12),
                        SizedBox(
                          width: 112,
                          height: 54,
                          child: FilledButton(
                            onPressed: isLoading ? null : _submitManualBarcode,
                            child: const Text('Sorgula'),
                          ),
                        ),
                      ],
                    ),
                  ],
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildCameraArea(BuildContext context) {
    final customBuilder = widget.cameraBuilder;
    if (customBuilder != null) {
      return customBuilder(context, _handleDetectedBarcode);
    }

    final controller = _cameraController!;
    return MobileScanner(
      controller: controller,
      onDetect: (BarcodeCapture capture) {
        for (final barcode in capture.barcodes) {
          final raw = barcode.rawValue;
          if (raw != null && raw.trim().isNotEmpty) {
            _handleDetectedBarcode(raw);
            break;
          }
        }
      },
      errorBuilder: (BuildContext context, MobileScannerException error) {
        return ScannerCameraErrorView(
          errorCode: error.errorCode,
          onRetry: () => controller.start(),
        );
      },
    );
  }
}

class ScannerCameraErrorView extends StatelessWidget {
  const ScannerCameraErrorView({
    super.key,
    required this.errorCode,
    required this.onRetry,
  });

  final MobileScannerErrorCode errorCode;
  final VoidCallback onRetry;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final isPermissionDenied =
        errorCode == MobileScannerErrorCode.permissionDenied;

    final title = isPermissionDenied
        ? 'Kamera İzni Gerekli'
        : 'Kamera Başlatılamadı';
    final description = isPermissionDenied
        ? 'Barkod taramak için kamera iznine izin verin veya aşağıdaki alandan barkodu elle girin.'
        : 'Kamera donanımına erişilemedi. Tekrar deneyebilir veya barkodu elle girebilirsiniz.';

    return Container(
      color: theme.colorScheme.surfaceContainerHighest,
      padding: const EdgeInsets.all(24),
      child: Center(
        child: ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: 360),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              Icon(
                isPermissionDenied
                    ? Icons.no_photography_outlined
                    : Icons.videocam_off_outlined,
                size: 56,
                color: theme.colorScheme.error,
              ),
              const SizedBox(height: 16),
              Text(
                title,
                style: theme.textTheme.titleLarge,
                textAlign: TextAlign.center,
              ),
              const SizedBox(height: 8),
              Text(
                description,
                style: theme.textTheme.bodyMedium,
                textAlign: TextAlign.center,
              ),
              const SizedBox(height: 20),
              OutlinedButton.icon(
                onPressed: onRetry,
                icon: const Icon(Icons.refresh),
                label: const Text('Kamerayı Tekrar Dene'),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class _ScannerErrorBanner extends StatelessWidget {
  const _ScannerErrorBanner({
    required this.error,
    required this.onRetry,
    required this.onDismiss,
  });

  final ScannerError error;
  final VoidCallback? onRetry;
  final VoidCallback onDismiss;

  @override
  Widget build(BuildContext context) {
    final colorScheme = Theme.of(context).colorScheme;
    final isNetwork = error.failureType == ScannerFailureType.network;
    final icon = isNetwork ? Icons.wifi_off : Icons.error_outline;
    final title = switch (error.failureType) {
      ScannerFailureType.network => 'Ağ Bağlantısı Yok',
      ScannerFailureType.notFound => 'Ürün Bulunamadı',
      ScannerFailureType.forbidden => 'Yetki Hatası',
      ScannerFailureType.invalidInput => 'Geçersiz Barkod',
      ScannerFailureType.server => 'Tarama Hatası',
    };

    return Material(
      color: colorScheme.errorContainer,
      child: Padding(
        padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
        child: Row(
          children: [
            Icon(icon, color: colorScheme.onErrorContainer),
            const SizedBox(width: 12),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                mainAxisSize: MainAxisSize.min,
                children: [
                  Text(
                    title,
                    style: TextStyle(
                      fontWeight: FontWeight.w700,
                      color: colorScheme.onErrorContainer,
                    ),
                  ),
                  Text(
                    error.message,
                    style: TextStyle(color: colorScheme.onErrorContainer),
                  ),
                ],
              ),
            ),
            if (onRetry != null)
              TextButton(
                onPressed: onRetry,
                child: const Text('Tekrar Dene'),
              ),
            IconButton(
              tooltip: 'Kapat',
              onPressed: onDismiss,
              icon: Icon(Icons.close, color: colorScheme.onErrorContainer),
            ),
          ],
        ),
      ),
    );
  }
}
