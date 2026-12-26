#
# To learn more about a Podspec see http://guides.cocoapods.org/syntax/podspec.html.
#
Pod::Spec.new do |s|
  s.name             = 'nearby_ble'
  s.version          = '0.1.0'
  s.summary          = 'BLE-based nearby P2P communication for multiplayer games.'
  s.description      = <<-DESC
Cross-platform BLE plugin for peer-to-peer nearby communication.
Uses CoreBluetooth for macOS↔iOS↔Android multiplayer gaming without internet.
                       DESC
  s.homepage         = 'https://github.com/nearbygames/nearby_games'
  s.license          = { :file => '../LICENSE' }
  s.author           = { 'Nearby Games' => 'dev@nearbygames.com' }
  s.source           = { :path => '.' }
  s.source_files = 'Classes/**/*'
  s.dependency 'FlutterMacOS'
  s.platform = :osx, '10.15'
  s.frameworks = 'CoreBluetooth'

  s.pod_target_xcconfig = {
    'DEFINES_MODULE' => 'YES',
  }
  s.swift_version = '5.0'
end
