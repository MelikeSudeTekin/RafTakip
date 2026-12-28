import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'package:raftakip_mobile/core/theme/app_theme.dart';
import 'package:raftakip_mobile/features/auth/presentation/auth_controller.dart';
import 'package:raftakip_mobile/features/auth/presentation/auth_home_screen.dart';
import 'package:raftakip_mobile/features/auth/presentation/login_screen.dart';

class RafTakipApp extends ConsumerStatefulWidget {
  const RafTakipApp({super.key, this.initializeOnStart = true});

  final bool initializeOnStart;

  @override
  ConsumerState<RafTakipApp> createState() => _RafTakipAppState();
}

class _RafTakipAppState extends ConsumerState<RafTakipApp> {
  @override
  void initState() {
    super.initState();
    if (widget.initializeOnStart) {
      Future.microtask(
        () => ref.read(authControllerProvider.notifier).initialize(),
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    final authState = ref.watch(authControllerProvider);

    return MaterialApp(
      title: 'RafTakip',
      debugShowCheckedModeBanner: false,
      theme: AppTheme.light(),
      home: switch (authState) {
        AuthChecking() => const _SessionCheckingScreen(),
        AuthUnauthenticated(:final errorMessage, :final isSubmitting) =>
          LoginScreen(errorMessage: errorMessage, isSubmitting: isSubmitting),
        AuthAuthenticated(:final user, :final isLoggingOut) => AuthHomeScreen(
          user: user,
          isLoggingOut: isLoggingOut,
        ),
      },
    );
  }
}

class _SessionCheckingScreen extends StatelessWidget {
  const _SessionCheckingScreen();

  @override
  Widget build(BuildContext context) {
    return const Scaffold(
      body: Center(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            CircularProgressIndicator(),
            SizedBox(height: 16),
            Text('Oturum kontrol ediliyor...'),
          ],
        ),
      ),
    );
  }
}
