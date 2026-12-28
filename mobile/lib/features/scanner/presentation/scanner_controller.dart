import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'package:raftakip_mobile/core/error/api_exception.dart';
import 'package:raftakip_mobile/features/scanner/data/scanner_repository_impl.dart';
import 'package:raftakip_mobile/features/scanner/domain/scanner_models.dart';
import 'package:raftakip_mobile/features/scanner/domain/scanner_repository.dart';

enum ScannerFailureType {
  notFound,
  network,
  invalidInput,
  forbidden,
  server,
}

sealed class ScannerState {
  const ScannerState();
}

final class ScannerIdle extends ScannerState {
  const ScannerIdle();
}

final class ScannerLoading extends ScannerState {
  const ScannerLoading({required this.barcode});

  final String barcode;
}

final class ScannerFound extends ScannerState {
  const ScannerFound({
    required this.result,
    this.isActionInProgress = false,
    this.actionSuccessMessage,
    this.actionErrorMessage,
  });

  final ProductScanResult result;
  final bool isActionInProgress;
  final String? actionSuccessMessage;
  final String? actionErrorMessage;

  ScannerFound copyWith({
    ProductScanResult? result,
    bool? isActionInProgress,
    String? actionSuccessMessage,
    String? actionErrorMessage,
    bool clearMessages = false,
  }) {
    return ScannerFound(
      result: result ?? this.result,
      isActionInProgress: isActionInProgress ?? this.isActionInProgress,
      actionSuccessMessage:
          clearMessages ? null : (actionSuccessMessage ?? this.actionSuccessMessage),
      actionErrorMessage:
          clearMessages ? null : (actionErrorMessage ?? this.actionErrorMessage),
    );
  }
}

final class ScannerError extends ScannerState {
  const ScannerError({
    required this.barcode,
    required this.failureType,
    required this.message,
  });

  final String barcode;
  final ScannerFailureType failureType;
  final String message;
}

class ScannerController extends Notifier<ScannerState> {
  ScannerRepository get _repository => ref.read(scannerRepositoryProvider);

  @override
  ScannerState build() => const ScannerIdle();

  void reset() {
    state = const ScannerIdle();
  }

  Future<void> lookupBarcode(String rawBarcode) async {
    final normalized = rawBarcode.trim();
    if (normalized.isEmpty) {
      state = const ScannerError(
        barcode: '',
        failureType: ScannerFailureType.invalidInput,
        message: 'Lütfen geçerli bir barkod girin veya okutun.',
      );
      return;
    }

    state = ScannerLoading(barcode: normalized);
    try {
      final result = await _repository.lookupByBarcode(normalized);
      state = ScannerFound(result: result);
    } on ApiException catch (error) {
      state = ScannerError(
        barcode: normalized,
        failureType: _mapFailureType(error),
        message: error.message,
      );
    } on Object {
      state = ScannerError(
        barcode: normalized,
        failureType: ScannerFailureType.server,
        message: 'Barkod sorgulanırken beklenmeyen bir hata oluştu.',
      );
    }
  }

  Future<void> refreshCurrentProduct() async {
    final current = state;
    if (current is! ScannerFound) return;
    await lookupBarcode(current.result.product.barcode);
  }

  Future<bool> submitLotIntake({
    required String lotNumber,
    required DateTime expirationDate,
    required int quantity,
    String reason = '',
  }) async {
    final current = state;
    if (current is! ScannerFound) return false;

    state = current.copyWith(isActionInProgress: true, clearMessages: true);
    try {
      final createdLot = await _repository.intakeLot(
        LotIntakeRequest(
          productId: current.result.product.id,
          lotNumber: lotNumber,
          expirationDate: expirationDate,
          quantity: quantity,
          reason: reason,
        ),
      );
      final refreshed = await _repository.lookupByBarcode(
        current.result.product.barcode,
      );
      state = ScannerFound(
        result: refreshed,
        actionSuccessMessage:
            'Mal kabul tamamlandı: ${createdLot.lotNumber} (+$quantity ${refreshed.product.unit}).',
      );
      return true;
    } on ApiException catch (error) {
      state = current.copyWith(
        isActionInProgress: false,
        actionErrorMessage: error.message,
      );
      return false;
    } on Object {
      state = current.copyWith(
        isActionInProgress: false,
        actionErrorMessage: 'Mal kabul sırasında beklenmeyen bir hata oluştu.',
      );
      return false;
    }
  }

  Future<bool> submitFefoOut({
    required int quantity,
    String reason = '',
  }) async {
    final current = state;
    if (current is! ScannerFound) return false;

    state = current.copyWith(isActionInProgress: true, clearMessages: true);
    try {
      final outResult = await _repository.fefoStockOut(
        FefoOutRequest(
          productId: current.result.product.id,
          quantity: quantity,
          reason: reason,
        ),
      );
      final refreshed = await _repository.lookupByBarcode(
        current.result.product.barcode,
      );
      state = ScannerFound(
        result: refreshed,
        actionSuccessMessage:
            'FEFO stok çıkışı tamamlandı: -${outResult.totalDeducted} ${refreshed.product.unit}.',
      );
      return true;
    } on ApiException catch (error) {
      state = current.copyWith(
        isActionInProgress: false,
        actionErrorMessage: error.message,
      );
      return false;
    } on Object {
      state = current.copyWith(
        isActionInProgress: false,
        actionErrorMessage: 'Stok çıkışı sırasında beklenmeyen bir hata oluştu.',
      );
      return false;
    }
  }

  Future<bool> submitLotAdjust({
    required int lotId,
    required String direction,
    required String movementType,
    required int quantity,
    required String reason,
  }) async {
    final current = state;
    if (current is! ScannerFound) return false;

    state = current.copyWith(isActionInProgress: true, clearMessages: true);
    try {
      final updatedLot = await _repository.adjustLot(
        LotAdjustRequest(
          lotId: lotId,
          direction: direction,
          movementType: movementType,
          quantity: quantity,
          reason: reason,
        ),
      );
      final refreshed = await _repository.lookupByBarcode(
        current.result.product.barcode,
      );
      final label = movementType == 'WASTE' ? 'Fire / Karantina' : 'Stok Düzeltme';
      state = ScannerFound(
        result: refreshed,
        actionSuccessMessage:
            '$label kaydedildi (${updatedLot.lotNumber}).',
      );
      return true;
    } on ApiException catch (error) {
      state = current.copyWith(
        isActionInProgress: false,
        actionErrorMessage: error.message,
      );
      return false;
    } on Object {
      state = current.copyWith(
        isActionInProgress: false,
        actionErrorMessage: 'LOT güncelleme sırasında beklenmeyen bir hata oluştu.',
      );
      return false;
    }
  }

  ScannerFailureType _mapFailureType(ApiException error) {
    final statusCode = error.statusCode;
    if (statusCode == null) {
      return ScannerFailureType.network;
    }
    if (statusCode == 404) {
      return ScannerFailureType.notFound;
    }
    if (statusCode == 400) {
      return ScannerFailureType.invalidInput;
    }
    if (statusCode == 403) {
      return ScannerFailureType.forbidden;
    }
    return ScannerFailureType.server;
  }
}

final scannerControllerProvider =
    NotifierProvider<ScannerController, ScannerState>(ScannerController.new);
