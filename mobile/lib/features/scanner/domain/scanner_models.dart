enum ExpiryRiskLevel {
  expired,
  critical,
  warning,
  safe,
}

class ProductSummary {
  const ProductSummary({
    required this.id,
    required this.storeId,
    required this.categoryId,
    required this.categoryName,
    required this.barcode,
    required this.name,
    required this.sku,
    required this.unit,
    required this.isActive,
  });

  final int id;
  final int storeId;
  final int categoryId;
  final String categoryName;
  final String barcode;
  final String name;
  final String sku;
  final String unit;
  final bool isActive;

  factory ProductSummary.fromJson(Map<String, dynamic> json) {
    return ProductSummary(
      id: (json['id'] as num).toInt(),
      storeId: (json['store'] as num).toInt(),
      categoryId: (json['category'] as num?)?.toInt() ?? 0,
      categoryName: json['category_name'] as String? ?? '',
      barcode: json['barcode'] as String? ?? '',
      name: json['name'] as String? ?? '',
      sku: json['sku'] as String? ?? '',
      unit: json['unit'] as String? ?? 'adet',
      isActive: json['is_active'] as bool? ?? true,
    );
  }
}

class LotBatchSummary {
  const LotBatchSummary({
    required this.id,
    required this.storeId,
    required this.productId,
    required this.productName,
    required this.barcode,
    required this.unit,
    required this.lotNumber,
    required this.expirationDate,
    required this.initialQuantity,
    required this.remainingQuantity,
    required this.status,
  });

  final int id;
  final int storeId;
  final int productId;
  final String productName;
  final String barcode;
  final String unit;
  final String lotNumber;
  final DateTime expirationDate;
  final int initialQuantity;
  final int remainingQuantity;
  final String status;

  bool get isActive => status == 'ACTIVE' && remainingQuantity > 0;

  ExpiryRiskLevel riskLevel({
    required int warningDays,
    required int criticalDays,
    DateTime? today,
  }) {
    final now = today ?? DateTime.now();
    final currentDate = DateTime(now.year, now.month, now.day);
    final expiryDate = DateTime(
      expirationDate.year,
      expirationDate.month,
      expirationDate.day,
    );
    final diffDays = expiryDate.difference(currentDate).inDays;

    if (diffDays < 0 || status == 'EXPIRED') {
      return ExpiryRiskLevel.expired;
    }
    if (diffDays <= criticalDays) {
      return ExpiryRiskLevel.critical;
    }
    if (diffDays <= warningDays) {
      return ExpiryRiskLevel.warning;
    }
    return ExpiryRiskLevel.safe;
  }

  String get formattedExpirationDate {
    final day = expirationDate.day.toString().padLeft(2, '0');
    final month = expirationDate.month.toString().padLeft(2, '0');
    final year = expirationDate.year.toString();
    return '$day.$month.$year';
  }

  factory LotBatchSummary.fromJson(Map<String, dynamic> json) {
    final rawDate = json['expiration_date'] as String? ?? '';
    return LotBatchSummary(
      id: (json['id'] as num).toInt(),
      storeId: (json['store'] as num).toInt(),
      productId: (json['product'] as num).toInt(),
      productName: json['product_name'] as String? ?? '',
      barcode: json['barcode'] as String? ?? '',
      unit: json['unit'] as String? ?? 'adet',
      lotNumber: json['lot_number'] as String? ?? '',
      expirationDate: DateTime.parse(rawDate),
      initialQuantity: (json['initial_quantity'] as num?)?.toInt() ?? 0,
      remainingQuantity: (json['remaining_quantity'] as num?)?.toInt() ?? 0,
      status: json['status'] as String? ?? 'ACTIVE',
    );
  }
}

class ProductScanResult {
  const ProductScanResult({
    required this.product,
    required this.lots,
  });

  final ProductSummary product;
  final List<LotBatchSummary> lots;

  int get totalAvailableQuantity {
    return lots
        .where((lot) => lot.isActive)
        .fold(0, (sum, lot) => sum + lot.remainingQuantity);
  }
}

class LotIntakeRequest {
  const LotIntakeRequest({
    required this.productId,
    required this.lotNumber,
    required this.expirationDate,
    required this.quantity,
    this.reason = '',
  });

  final int productId;
  final String lotNumber;
  final DateTime expirationDate;
  final int quantity;
  final String reason;

  Map<String, dynamic> toJson() {
    final month = expirationDate.month.toString().padLeft(2, '0');
    final day = expirationDate.day.toString().padLeft(2, '0');
    return {
      'product': productId,
      'lot_number': lotNumber.trim(),
      'expiration_date': '${expirationDate.year}-$month-$day',
      'quantity': quantity,
      'reason': reason.trim(),
    };
  }
}

class FefoOutRequest {
  const FefoOutRequest({
    required this.productId,
    required this.quantity,
    this.reason = '',
  });

  final int productId;
  final int quantity;
  final String reason;

  Map<String, dynamic> toJson() {
    return {
      'product': productId,
      'quantity': quantity,
      'reason': reason.trim(),
    };
  }
}

class LotAdjustRequest {
  const LotAdjustRequest({
    required this.lotId,
    required this.direction,
    required this.movementType,
    required this.quantity,
    required this.reason,
  });

  final int lotId;
  final String direction;
  final String movementType;
  final int quantity;
  final String reason;

  Map<String, dynamic> toJson() {
    return {
      'direction': direction,
      'movement_type': movementType,
      'quantity': quantity,
      'reason': reason.trim(),
    };
  }
}

class FefoOutResult {
  const FefoOutResult({
    required this.totalDeducted,
  });

  final int totalDeducted;
}
