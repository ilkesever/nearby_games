import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:game_framework/game_framework.dart';
import 'package:shared_preferences/shared_preferences.dart';

class _Recorder implements UsageBackend {
  final events = <(String, Map<String, Object>)>[];
  int starts = 0, stops = 0;
  bool broken = false;

  @override
  Future<void> start() async {
    if (broken) throw StateError('no project');
    starts++;
  }

  @override
  Future<void> stop() async => stops++;

  @override
  Future<void> log(String name, Map<String, Object> details) async {
    if (broken) throw StateError('failed');
    events.add((name, details));
  }

  List<String> get names => [for (final (name, _) in events) name];
}

void main() {
  late _Recorder recorder;
  late BuildContext home;

  Future<void> open(
    WidgetTester tester, {
    required bool mustAsk,
    Map<String, Object> stored = const {},
    Locale? locale,
    bool broken = false,
  }) async {
    SharedPreferences.setMockInitialValues(stored);
    recorder = _Recorder()..broken = broken;
    Usage.reset(recorder, mustAsk: mustAsk);
    await tester.pumpWidget(
      MaterialApp(
        key: UniqueKey(),
        locale: locale,
        navigatorObservers: [GameRouteObserver()],
        localizationsDelegates: const [
          GameFrameworkLocalizations.delegate,
          GlobalMaterialLocalizations.delegate,
          GlobalWidgetsLocalizations.delegate,
          GlobalCupertinoLocalizations.delegate,
        ],
        supportedLocales: GameFrameworkLocalizations.supportedLocales,
        home: Builder(
          builder: (context) {
            home = context;
            return const Scaffold(body: UsageLink());
          },
        ),
      ),
    );
    await tester.pumpAndSettle();
  }

  Future<void> openGame(WidgetTester tester, RouteSettings settings) async {
    Navigator.push(
      home,
      MaterialPageRoute<void>(
        settings: settings,
        builder: (_) => const Text('game'),
      ),
    );
    await tester.pumpAndSettle();
  }

  testWidgets('where asking is needed nothing starts before "Allow"', (
    tester,
  ) async {
    await open(tester, mustAsk: true);
    expect(find.text('Help us improve the game?'), findsOneWidget);
    await Usage.log('too_early');
    await tester.tapAt(const Offset(10, 10)); // not a way around the question
    await tester.pumpAndSettle();
    expect(recorder.starts, 0);
    expect(find.text('Allow'), findsOneWidget);

    await tester.tap(find.text('Allow'));
    await tester.pumpAndSettle();
    await Usage.log('now');
    expect(recorder.names, ['now']);
    await open(tester, mustAsk: true, stored: {'usage_allowed': true});
    expect(find.text('Allow'), findsNothing);
    expect(recorder.starts, 1);
  });

  testWidgets('a refusal lasts, everywhere', (tester) async {
    await open(tester, mustAsk: true);
    await tester.tap(find.text("Don't allow"));
    await tester.pumpAndSettle();
    await openGame(tester, GameRouteObserver.nearby);
    Navigator.pop(home);
    await tester.pumpAndSettle();
    expect(recorder.starts, 0);
    expect(recorder.events, isEmpty);
    for (final mustAsk in [true, false]) {
      await open(tester, mustAsk: mustAsk, stored: {'usage_allowed': false});
      expect(find.text('Allow'), findsNothing);
      expect(recorder.starts, 0);
    }
  });

  testWidgets('elsewhere it starts and can be switched off', (tester) async {
    await open(tester, mustAsk: false);
    expect(find.text('Allow'), findsNothing);
    expect(recorder.starts, 1);
    await tester.tap(find.text('Usage data'));
    await tester.pumpAndSettle();
    await tester.tap(find.text("Don't allow"));
    await tester.pumpAndSettle();
    await Usage.log('late');
    expect(recorder.stops, 1);
    expect(recorder.events, isEmpty);
  });

  testWidgets('games: left, finished, played again', (tester) async {
    await open(tester, mustAsk: false);
    await openGame(tester, GameRouteObserver.settings);
    Navigator.pop(home);
    await tester.pumpAndSettle();
    await openGame(tester, GameRouteObserver.nearby);
    Usage.gameFinished();
    Usage.gameFinished();
    await Usage.gameStarted('nearby');
    Navigator.pop(home);
    await tester.pumpAndSettle();
    final seen = [
      for (final (name, details) in recorder.events)
        '$name ${details['mode']} ${details['number'] ?? details['finished']}',
    ];
    expect(seen, [
      'game_start local 1',
      'game_end local 0',
      'game_start nearby 2',
      'game_end nearby 1',
      'game_start nearby 3',
      'game_end nearby 0',
    ]);
  });

  testWidgets('a broken service never reaches the game', (tester) async {
    await open(tester, mustAsk: false, broken: true);
    await openGame(tester, GameRouteObserver.settings);
    Navigator.pop(home);
    await tester.pumpAndSettle();
    expect(tester.takeException(), isNull);
  });

  testWidgets('the question fits a small screen in every language', (
    tester,
  ) async {
    tester.view.physicalSize = const Size(320, 480);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.reset);
    for (final locale in GameFrameworkLocalizations.supportedLocales) {
      await open(tester, mustAsk: true, locale: locale);
      final l10n = GameFrameworkLocalizations.of(home);
      expect(tester.takeException(), isNull);
      if (locale.languageCode != 'en') {
        expect(l10n.usageBody, isNot(startsWith('May we')));
      }
      expect(
        tester.getSize(find.widgetWithText(OutlinedButton, l10n.usageYes)),
        tester.getSize(find.widgetWithText(OutlinedButton, l10n.usageNo)),
      );
      await tester.ensureVisible(find.text(l10n.usageNo));
      await tester.tap(find.text(l10n.usageNo));
      await tester.pumpAndSettle();
    }
  });
}
