"""mDNS 自动发现：监听 _nearmic._tcp 广播"""

import socket
from threading import Event
from zeroconf import ServiceBrowser, Zeroconf, ServiceStateChange

SERVICE_TYPE = "_nearmic._tcp.local."


class MdnsScanner:
    """监听局域网内的 NearMic Android 设备"""

    def __init__(self):
        self.zeroconf = Zeroconf()
        self._devices: dict[str, tuple[str, int]] = {}  # name -> (ip, port)
        self._on_device_found = None
        self._on_device_lost = None

    def set_callbacks(self, on_found=None, on_lost=None):
        self._on_device_found = on_found
        self._on_device_lost = on_lost

    def _on_service_state_change(self, zeroconf, service_type, name, state_change):
        if state_change is ServiceStateChange.Added:
            info = zeroconf.get_service_info(service_type, name)
            if info:
                # info.parsed_addresses() is available in newer zeroconf
                addresses = info.parsed_addresses()
                if addresses:
                    ip = addresses[0]
                    port = info.port
                    device_name = name.replace(f".{SERVICE_TYPE}", "")
                    self._devices[device_name] = (ip, port)
                    print(f"[NearMic] 发现设备: {device_name} @ {ip}:{port}")
                    if self._on_device_found:
                        self._on_device_found(device_name, ip, port)

        elif state_change is ServiceStateChange.Removed:
            device_name = name.replace(f".{SERVICE_TYPE}", "")
            self._devices.pop(device_name, None)
            print(f"[NearMic] 设备离线: {device_name}")
            if self._on_device_lost:
                self._on_device_lost(device_name)

    def start(self):
        print("[NearMic] 开始扫描 mDNS 设备...")
        self.browser = ServiceBrowser(
            self.zeroconf, SERVICE_TYPE, handlers=[self._on_service_state_change]
        )

    def stop(self):
        self.zeroconf.close()

    def get_devices(self):
        return dict(self._devices)
