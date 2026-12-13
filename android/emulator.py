#!/usr/bin/env python3
"""Create or remove an isolated, silent SDK 36 test device, without avdmanager."""
from pathlib import Path
import os, secrets, shutil, socket, subprocess, sys, time

SDK = Path(os.getenv('ANDROID_HOME') or os.getenv('ANDROID_SDK_ROOT') or Path.home() / 'Library/Android/sdk')
IMAGE = 'system-images/android-36/google_apis/arm64-v8a/'
ROOT = Path(__file__).resolve().parent / 'build' / 'test-avd'
ADB = str(SDK / 'platform-tools/adb')
EMU = str(SDK / 'emulator/emulator')
ENV = dict(os.environ, ANDROID_HOME=str(SDK), ANDROID_SDK_ROOT=str(SDK),
           ANDROID_AVD_HOME=str(ROOT), ANDROID_EMULATOR_HOME=str(ROOT))
STATE = ROOT / 'device.txt'


def free_ports(port):
    try:
        with socket.socket() as a, socket.socket() as b:
            a.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            b.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            a.bind(('127.0.0.1', port))
            b.bind(('127.0.0.1', port + 1))
        return True
    except OSError:
        return False


def adb(serial, *args):
    cp = subprocess.run([ADB, '-s', serial, *args], stdout=subprocess.PIPE,
                        stderr=subprocess.DEVNULL, text=True, timeout=15)
    return cp.stdout.strip() if cp.returncode == 0 else ''


def own_device(serial, name):
    return adb(serial, 'emu', 'avd', 'name').splitlines()[:1] == [name]


def remove():
    if not STATE.is_file() or ROOT.is_symlink():
        sys.exit('Нет временного устройства ДиноПарка.')
    name, serial = STATE.read_text().strip().splitlines()
    port = int(serial.split('-')[1])
    if not name.startswith('DinoParkTest_') or not (ROOT / (name + '.ini')).is_file():
        sys.exit('Не удалось проверить имя временного устройства.')
    if own_device(serial, name):
        print(adb(serial, 'emu', 'kill'))
    for _ in range(60):
        if free_ports(port) and not (ROOT / (name + '.avd') / 'hardware-qemu.ini.lock').exists():
            shutil.rmtree(ROOT)
            print('Временное устройство удалено.')
            return
        time.sleep(1)
    sys.exit('Устройство ещё работает либо порт занят. Повторите удаление позже.')


def start():
    if not (SDK / IMAGE / 'system.img').is_file():
        sys.exit('Не найден образ Android 36 Google APIs arm64-v8a.')
    if ROOT.exists():
        sys.exit('Сначала завершите предыдущий тест командой android/emulator.py remove')
    port = next(p for p in range(5584, 5553, -2) if free_ports(p))
    serial = 'emulator-' + str(port)
    name = 'DinoParkTest_' + secrets.token_hex(5)
    avd = ROOT / (name + '.avd')
    avd.mkdir(parents=True)
    (ROOT / (name + '.ini')).write_text(f'avd.ini.encoding=UTF-8\npath={avd}\ntarget=android-36\n')
    (avd / 'config.ini').write_text(f'''AvdId={name}
avd.ini.displayname={name}
abi.type=arm64-v8a
tag.id=google_apis
tag.display=Google APIs
image.sysdir.1={IMAGE}
hw.cpu.arch=arm64
hw.cpu.ncore=4
hw.ramSize=2560
hw.lcd.width=1080
hw.lcd.height=2340
hw.lcd.density=420
hw.mainKeys=no
hw.keyboard=yes
hw.audioInput=no
hw.audioOutput=no
hw.gpu.enabled=yes
hw.gpu.mode=auto
hw.sdCard=no
hw.camera.back=none
hw.camera.front=none
hw.gps=no
hw.battery=yes
disk.dataPartition.size=4G
vm.heapSize=384
showDeviceFrame=no
''')
    STATE.write_text(name + '\n' + serial + '\n')
    cmd = [EMU, '-avd', name, '-port', str(port), '-no-window', '-no-boot-anim',
           '-no-audio', '-no-snapshot', '-no-metrics', '-crash-report-mode', 'disabled',
           '-gpu', 'auto', '-network-user-mode-options', 'restrict=on',
           '-wifi-user-mode-options', 'restrict=on']
    with (ROOT / 'emulator.log').open('wb') as logfile:
        proc = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=logfile,
                                stderr=subprocess.STDOUT, env=ENV, start_new_session=True)
    print('Запуск', name, serial, flush=True)
    for _ in range(150):
        if proc.poll() is not None:
            sys.exit('Ошибка запуска. См. ' + str(ROOT / 'emulator.log'))
        if adb(serial, 'shell', 'getprop', 'sys.boot_completed') == '1' and own_device(serial, name):
            adb(serial, 'shell', 'input', 'keyevent', 'KEYCODE_WAKEUP')
            adb(serial, 'shell', 'wm', 'dismiss-keyguard')
            adb(serial, 'shell', 'settings', 'put', 'system', 'screen_off_timeout', '1800000')
            print(f'Готово. adb -s {serial} install -r ДиноПарк.apk')
            return
        time.sleep(1)
    sys.exit('Загрузка не завершена. См. ' + str(ROOT / 'emulator.log'))


if __name__ == '__main__':
    if sys.argv[1:] in ([], ['start']):
        start()
    elif sys.argv[1:] == ['remove']:
        remove()
    else:
        sys.exit('Пример запуска: android/emulator.py [start|remove]')
