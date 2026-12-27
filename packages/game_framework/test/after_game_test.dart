import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:game_framework/game_framework.dart';
import 'package:shared_preferences/shared_preferences.dart';

const _title = 'Like the game? Follow us!';
const _reviews = MethodChannel('dev.britannio.in_app_review');

int _daysAgo(int days) => DateTime.now()
    .subtract(Duration(days: days, minutes: 1))
    .millisecondsSinceEpoch;

void main() {
  late BuildContext screen;
  late int ratings;

  Future<void> start(
    WidgetTester tester,
    Map<String, Object> stored, {
    Locale? locale,
  }) async {
    SharedPreferences.setMockInitialValues(stored);
    ratings = 0;
    tester.binding.defaultBinaryMessenger.setMockMethodCallHandler(_reviews, (
      call,
    ) async {
      if (call.method == 'requestReview') ratings++;
      return call.method == 'isAvailable' ? true : null;
    });
    await tester.pumpWidget(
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
    await tester.pumpAndSettle();
  }

  /// Finishes a game, dismisses any invitation and says what was asked for.
  Future<String> play(WidgetTester tester, {bool stillOver = true}) async {
    final before = ratings;
    AfterGame.onGameCompleted(screen, stillOver: () => stillOver);
    await tester.pump(AfterGame.delay);
    await tester.pumpAndSettle();
    final invited = find.text(_title).evaluate().isNotEmpty;
    if (invited) {
      await tester.tap(find.text('Not now'));
      await tester.pumpAndSettle();
    }
    return '${ratings > before ? 'R' : ''}${invited ? 'I' : ''}';
  }

  testWidgets('a new player: rating after game 2, invitation after game 3', (
    tester,
  ) async {
    await start(tester, {});
    final asked = [for (var i = 0; i < 9; i++) await play(tester)];
    expect(asked, ['', 'R', 'I', '', '', '', '', '', '']);
  });

  testWidgets('the invitation returns after five games and three days', (
    tester,
  ) async {
    for (final (game, days, expected) in [
      (15, 3, 'I'),
      (16, 3, ''),
      (15, 2, ''),
    ]) {
      await start(tester, {
        'rating_games_count': 19,
        'rating_last_review_ms': _daysAgo(5),
        'follow_last_shown_game': game,
        'follow_last_shown_ms': _daysAgo(days),
      });
      expect(await play(tester), expected, reason: '$game $days');
    }
  });

  testWidgets('the rating returns after 30 days and goes first', (
    tester,
  ) async {
    await start(tester, {
      'rating_games_count': 40,
      'rating_last_review_ms': _daysAgo(30),
    });
    expect(await play(tester), 'R');
    expect(await play(tester), 'I');
  });

  testWidgets('nobody is asked for what they have already opened', (
    tester,
  ) async {
    await start(tester, {
      'rating_games_count': 40,
      'rating_opened': true,
      'follow_opened': true,
    });
    expect(await play(tester), '');
  });

  testWidgets('a new game that has begun is not interrupted', (tester) async {
    await start(tester, {'rating_games_count': 40});
    expect(await play(tester, stillOver: false), '');
    expect(await play(tester), 'R');
  });

  testWidgets('fits a small screen in every language', (tester) async {
    tester.view.physicalSize = const Size(320, 480);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.reset);
    for (final locale in GameFrameworkLocalizations.supportedLocales) {
      await start(tester, {
        'rating_games_count': 9,
        'rating_opened': true,
      }, locale: locale);
      final l10n = GameFrameworkLocalizations.of(screen);
      if (locale.languageCode != 'en') {
        expect(l10n.followTitle, isNot(_title));
        expect(l10n.rateLink, isNot('Rate the app'));
      }
      AfterGame.onGameCompleted(screen);
      await tester.pump(AfterGame.delay);
      await tester.pumpAndSettle();
      expect(find.text(l10n.followTitle), findsOneWidget);
      expect(tester.takeException(), isNull);
      await tester.ensureVisible(find.text(l10n.followLater));
      await tester.tap(find.text(l10n.followLater));
      await tester.pumpAndSettle();
    }
  });
}
