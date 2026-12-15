import 'package:flutter_test/flutter_test.dart';
import 'package:forex_intelligence_mobile/main.dart';

void main() {
  testWidgets('shows the mobile client foundation', (tester) async {
    await tester.pumpWidget(const ProductApp());
    expect(find.text('Forex Intelligence mobile foundation'), findsOneWidget);
  });
}
