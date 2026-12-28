import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'package:raftakip_mobile/features/auth/domain/auth_models.dart';
import 'package:raftakip_mobile/features/auth/presentation/auth_controller.dart';
import 'package:raftakip_mobile/features/scanner/presentation/barcode_scanner_screen.dart';

class AuthHomeScreen extends ConsumerWidget {
  const AuthHomeScreen({
    super.key,
    required this.user,
    this.isLoggingOut = false,
  });

  final AuthUser user;
  final bool isLoggingOut;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final theme = Theme.of(context);
    final storeName = user.store?.name ?? 'Atanmış mağaza yok';

    return Scaffold(
      appBar: AppBar(
        title: const Text('RafTakip'),
        actions: [
          IconButton(
            tooltip: 'Çıkış Yap',
            onPressed: isLoggingOut
                ? null
                : () => ref.read(authControllerProvider.notifier).logout(),
            icon: isLoggingOut
                ? const SizedBox(
                    width: 20,
                    height: 20,
                    child: CircularProgressIndicator(strokeWidth: 2),
                  )
                : const Icon(Icons.logout),
          ),
        ],
      ),
      body: SafeArea(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Card(
                child: Padding(
                  padding: const EdgeInsets.all(16),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        'Hoş geldiniz, ${user.displayName}',
                        style: theme.textTheme.titleLarge,
                      ),
                      const SizedBox(height: 8),
                      Text('Rol: ${user.roleLabel}'),
                      const SizedBox(height: 4),
                      Text('Mağaza: $storeName'),
                    ],
                  ),
                ),
              ),
              const SizedBox(height: 24),
              FilledButton.icon(
                onPressed: isLoggingOut
                    ? null
                    : () => Navigator.of(context).push<void>(
                        MaterialPageRoute<void>(
                          builder: (_) => BarcodeScannerScreen(user: user),
                        ),
                      ),
                icon: const Icon(Icons.qr_code_scanner),
                label: const Text('Barkod Tara'),
              ),
              const SizedBox(height: 12),
              Text(
                'Ürün barkodunu okutarak LOT kabulü ve FEFO hızlı stok çıkışı yapabilirsiniz.',
                style: theme.textTheme.bodyMedium,
              ),
            ],
          ),
        ),
      ),
    );
  }
}
