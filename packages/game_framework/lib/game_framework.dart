/// Shared framework for turn-based multiplayer games over BLE.
///
/// This package provides:
/// - [GameEngine] — Abstract interface for game rules and validation.
/// - [GameState] — Abstract interface for game state.
/// - [GameSession] — Manages game communication over BLE.
/// - [LobbyScreen] — Reusable UI for discovering and connecting to players.
/// - [GameScaffold] — Shared game chrome (status bar, actions, etc.).
/// - [AfterGame] — Asks for a rating or an Instagram follow after a game.
/// - [GameRouteObserver] — Tells [AfterGame] when a player leaves a game.
/// - [FollowLink], [RateLink] — The same as permanent links.
/// - [Usage], [UsageLink] — Usage data, only as far as the player allows.
export 'src/game_engine.dart';
export 'src/game_state.dart';
export 'src/game_session.dart';
export 'src/game_player.dart';
export 'src/widgets/lobby_screen.dart';
export 'src/widgets/game_scaffold.dart';
export 'src/widgets/after_game.dart';
export 'src/usage.dart';
export 'src/widgets/usage_link.dart';
export 'src/l10n/game_framework_localizations.dart';
