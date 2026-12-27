import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:game_framework/game_framework.dart';
import 'package:shared_preferences/shared_preferences.dart';

const _title = 'Like the game? Follow us!';
const _game = 'the game';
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
        navigatorObservers: [GameRouteObserver()],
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

  /// Opens a game, stays for [time] and goes back without finishing it.
  Future<bool> leave(WidgetTester tester, Duration time) async {
    // As from the lobby, which the game replaces.
    Navigator.push(
      screen,
      MaterialPageRoute<void>(builder: (_) => const Text('lobby')),
    );
    await tester.pumpAndSettle();
    Navigator.pushReplacement(
      tester.element(find.text('lobby')),
      MaterialPageRoute<void>(
        settings: GameRouteObserver.settings,
        builder: (_) => const Scaffold(body: Text(_game)),
      ),
    );
    await tester.pumpAndSettle();
    expect(find.text(_game), findsOneWidget);
    await tester.pump(time);
    Navigator.pop(screen);
    await tester.pumpAndSettle();
    expect(find.text(_game), findsNothing);
    return find.text(_title).evaluate().isNotEmpty;
  }

  testWidgets('the first finished game asks for a rating, only that', (
    tester,
  ) async {
    await start(tester, {});
    expect(await play(tester), 'R');
    expect(await play(tester), '');
    expect(await leave(tester, const Duration(minutes: 5)), isFalse);
  });

  testWidgets('ten minutes after the rating the invitation follows, once', (
    tester,
  ) async {
    final rated = DateTime.now().subtract(const Duration(minutes: 11));
    await start(tester, {
      'rating_last_review_ms': rated.millisecondsSinceEpoch,
    });
    expect(await play(tester), 'I');
    expect(await play(tester), '');
  });

  testWidgets('leaving an unfinished game invites, a quick look does not', (
    tester,
  ) async {
    await start(tester, {});
    expect(await leave(tester, const Duration(seconds: 20)), isFalse);
    expect(await leave(tester, const Duration(minutes: 2)), isTrue);
    expect(ratings, 0);
  });

  testWidgets('both return: invitation after 3 days, rating after 30', (
    tester,
  ) async {
    for (final (rated, invited, expected) in [
      (29, 2, ''),
      (29, 3, 'I'),
      (30, 3, 'R'),
    ]) {
      await start(tester, {
        'rating_last_review_ms': _daysAgo(rated),
        'follow_last_shown_ms': _daysAgo(invited),
      });
      expect(await play(tester), expected, reason: '$rated $invited');
    }
  });

  testWidgets('nobody is asked for what they have already opened', (
    tester,
  ) async {
    await start(tester, {'rating_opened': true, 'follow_opened': true});
    expect(await play(tester), '');
    expect(await leave(tester, const Duration(minutes: 5)), isFalse);
  });

  testWidgets('a new game that has begun is not interrupted', (tester) async {
    await start(tester, {});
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
