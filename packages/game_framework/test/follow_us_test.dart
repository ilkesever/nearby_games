import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:game_framework/game_framework.dart';
import 'package:shared_preferences/shared_preferences.dart';

const _title = 'Can you solve our latest puzzle?';

void main() {
  late BuildContext screen;

  Future<void> start(WidgetTester tester, {Locale? locale}) =>
      tester.pumpWidget(
        MaterialApp(
          locale: locale,
          localizationsDelegates: const [
            GameFrameworkLocalizations.delegate,
            GlobalMaterialLocalizations.delegate,
            GlobalWidgetsLocalizations.delegate,
            GlobalCupertinoLocalizations.delegate,
          ],
          supportedLocales: GameFrameworkLocalizations.supportedLocales,
          home: Builder(
            builder: (context) {
              screen = context;
              return const Scaffold(body: FollowLink());
            },
          ),
        ),
      );

  Future<void> finishGame(WidgetTester tester, {bool busy = false}) async {
    final done = FollowInvite.onGameCompleted(screen, busy: busy);
    await tester.pump(FollowInvite.delay);
    await tester.pumpAndSettle();
    if (find.text(_title).evaluate().isEmpty) await done;
  }

  setUp(() => SharedPreferences.setMockInitialValues({}));

  testWidgets('appears after the third game, not again right away', (
    tester,
  ) async {
    await start(tester);
    await tester.pumpAndSettle();
    await finishGame(tester);
    await finishGame(tester);
    expect(find.text(_title), findsNothing);
    await finishGame(tester);
    expect(find.text(_title), findsOneWidget);
    await tester.tap(find.text('Not now'));
    await tester.pumpAndSettle();
    await finishGame(tester);
    expect(find.text(_title), findsNothing);
  });

  testWidgets('waits while the rating prompt is up', (tester) async {
    SharedPreferences.setMockInitialValues({'follow_games_count': 5});
    await start(tester);
    await tester.pumpAndSettle();
    await finishGame(tester, busy: true);
    expect(find.text(_title), findsNothing);
    await finishGame(tester);
    expect(find.text(_title), findsOneWidget);
  });

  testWidgets('returns once after 30 days, then never', (tester) async {
    final old = DateTime.now().subtract(const Duration(days: 31));
    for (final (shown, matcher) in [(1, findsOneWidget), (2, findsNothing)]) {
      SharedPreferences.setMockInitialValues({
        'follow_games_count': 9,
        'follow_times_shown': shown,
        'follow_last_shown_ms': old.millisecondsSinceEpoch,
      });
      await start(tester);
      await tester.pumpAndSettle();
      await finishGame(tester);
      expect(find.text(_title), matcher);
      if (shown == 1) {
        await tester.tap(find.text('Not now'));
        await tester.pumpAndSettle();
      }
    }
  });

  testWidgets('stays away if a new game has begun', (tester) async {
    SharedPreferences.setMockInitialValues({'follow_games_count': 9});
    await start(tester);
    await tester.pumpAndSettle();
    final done =
        FollowInvite.onGameCompleted(screen, stillOver: () => false);
    await tester.pump(FollowInvite.delay);
    await tester.pumpAndSettle();
    await done;
    expect(find.text(_title), findsNothing);
  });

  testWidgets('never asks someone who opened the page', (tester) async {
    SharedPreferences.setMockInitialValues({
      'follow_games_count': 9,
      'follow_opened': true,
    });
    await start(tester);
    await tester.pumpAndSettle();
    await finishGame(tester);
    expect(find.text(_title), findsNothing);
  });

  testWidgets('fits a small screen in every language', (tester) async {
    tester.view.physicalSize = const Size(320, 480);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.reset);
    for (final locale in GameFrameworkLocalizations.supportedLocales) {
      SharedPreferences.setMockInitialValues({'follow_games_count': 9});
      await start(tester, locale: locale);
      await tester.pumpAndSettle();
      final l10n = GameFrameworkLocalizations.of(screen);
      if (locale.languageCode != 'en') {
        expect(l10n.followTitle, isNot(_title));
      }
      FollowInvite.onGameCompleted(screen);
      await tester.pump(FollowInvite.delay);
      await tester.pumpAndSettle();
      expect(find.text(l10n.followTitle), findsOneWidget);
      expect(tester.takeException(), isNull);
      await tester.tap(find.text(l10n.followLater));
      await tester.pumpAndSettle();
    }
  });
}
