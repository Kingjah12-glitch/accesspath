import 'dart:convert';
import 'package:http/http.dart' as http;

/// Set with: flutter run --dart-define=API_URL=http://192.168.x.x:8000
/// Android emulator reaches your PC at http://10.0.2.2:8000
const String apiBase = String.fromEnvironment('API_URL', defaultValue: 'http://10.0.2.2:8000');

class ApiException implements Exception {
  final String message;
  ApiException(this.message);
  @override
  String toString() => message;
}

/// "34715.75" -> "₦34,715.75"  (formatting only, never arithmetic)
String naira(String amount) {
  final parts = amount.split('.');
  final whole = parts[0].replaceAllMapped(RegExp(r'\B(?=(\d{3})+(?!\d))'), (_) => ',');
  final frac = parts.length > 1 ? parts[1].padRight(2, '0').substring(0, 2) : '00';
  return '\u20a6$whole.$frac';
}

class UploadResult {
  /// Raw transactions from the server. Sent back unchanged with every question.
  final List<dynamic> items;
  final int count;
  final String totalIn;
  final String totalOut;
  final bool balancesOk;
  final int skippedRows;
  final List<String> anomalies;
  UploadResult(this.items, this.count, this.totalIn, this.totalOut, this.balancesOk, this.skippedRows, this.anomalies);
}

class Answer {
  final String text;
  final String operation;
  final List<String> lines; // matched transactions, ready to read out
  Answer(this.text, this.operation, this.lines);
}

String _errorOf(dynamic body, String fallback) =>
    body is Map && body['message'] != null ? body['message'].toString() : fallback;

dynamic _decode(http.Response res) {
  try {
    return jsonDecode(utf8.decode(res.bodyBytes));
  } catch (_) {
    return null;
  }
}

const _unreachable = 'Could not reach the AccessPath server. Check your connection and try again.';

class Api {
  /// POST /documents  (PDF, scanned PDF, or JPG/PNG photo)
  static Future<UploadResult> upload(String filename, List<int> bytes) async {
    try {
      final req = http.MultipartRequest('POST', Uri.parse('$apiBase/documents'))
        ..files.add(http.MultipartFile.fromBytes('file', bytes, filename: filename));
      final res = await http.Response.fromStream(await req.send().timeout(const Duration(seconds: 120)));
      final body = _decode(res);
      if (res.statusCode != 200) throw ApiException(_errorOf(body, 'Sorry, the statement could not be read.'));
      if (body['status'] != 'success') {
        throw ApiException((body['user_message'] ?? 'That file type is not supported yet.').toString());
      }
      final s = body['summary'];
      final diag = body['diagnostics'] ?? {};
      return UploadResult(
        List<dynamic>.from(body['items'] ?? const []),
        body['transactions'] ?? 0,
        s['total_in'].toString(),
        s['total_out'].toString(),
        body['balances_check'] == true,
        (diag['skipped_rows'] ?? 0) as int,
        List<String>.from(diag['anomalies'] ?? const []),
      );
    } on ApiException {
      rethrow;
    } catch (_) {
      throw ApiException(_unreachable);
    }
  }

  /// POST /query  (the server is stateless: we send the transactions back each time)
  static Future<Answer> ask(List<dynamic> items, String question) async {
    try {
      final res = await http
          .post(Uri.parse('$apiBase/query'),
              headers: {'Content-Type': 'application/json'},
              body: jsonEncode({'question': question, 'transactions': items}))
          .timeout(const Duration(seconds: 45));
      final body = _decode(res);
      if (res.statusCode != 200) throw ApiException(_errorOf(body, 'Sorry, something went wrong. Please try again.'));
      final lines = <String>[];
      final result = body['result'];
      if (result is List) {
        for (final t in result) {
          final isOut = (double.tryParse(t['debit'].toString()) ?? 0) > 0;
          final amount = naira(isOut ? t['debit'].toString() : t['credit'].toString());
          lines.add('${t['date']}, ${t['description']}, ${isOut ? 'out' : 'in'} $amount');
        }
      }
      return Answer(body['user_message'].toString(), body['operation_used'].toString(), lines);
    } on ApiException {
      rethrow;
    } catch (_) {
      throw ApiException(_unreachable);
    }
  }
}
