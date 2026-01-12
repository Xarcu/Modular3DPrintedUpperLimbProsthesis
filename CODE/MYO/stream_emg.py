import matplotlib
matplotlib.use('TkAgg')
import matplotlib.pyplot as plt
import numpy as np
from pyomyo import Myo
import collections
import threading
import time
import sys

# 1. Buffers
n_channels = 8
buffer_size = 200
data_buffer = [collections.deque([0.0]*buffer_size, maxlen=buffer_size) for _ in range(n_channels)]

def proc_emg(emg, moving):
    for i in range(n_channels):
        data_buffer[i].append(emg[i])

# 2. Hard-Reset Connection
print("Searching for Myo Armband on COM5...")
m = Myo(tty='COM5') # Forced port specification

try:
    m.connect()
    time.sleep(2)
    
    print("Sending Hard-Unlock Commands...")
    # Step A: Force Unlock and Mode 2 (Filtered EMG)
    m.write_attr(0x19, b'\x0a\x03\x01\x01\x01') # Unlock
    time.sleep(0.1)
    m.write_attr(0x19, b'\x01\x03\x02\x01\x01') # EMG Mode 2
    time.sleep(0.1)
    m.write_attr(0x19, b'\x09\x01\x01')         # Disable Sleep
    
    # Step B: Direct Descriptor Enable (Crucial for FW 1.5)
    # This manually opens the 'valves' for data packets
    descriptors = [0x28, 0x2c, 0x30, 0x34]
    for desc in descriptors:
        m.write_attr(desc, b'\x01\x00')
    
    m.vibrate(3) # Triple buzz = Success
    m.add_emg_handler(proc_emg)
    print("SYSTEM READY. Perform Wave Out + Double Tap.")

except Exception as e:
    print(f"Error: {e}")
    sys.exit()

# 3. Background Thread
def collect_data():
    while True:
        try:
            m.run()
        except:
            break

data_thread = threading.Thread(target=collect_data, daemon=True)
data_thread.start()

# 4. Plotting
plt.ion()
fig, axes = plt.subplots(n_channels, 1, figsize=(6, 8), sharex=True)
lines = [axes[i].plot(np.arange(buffer_size), [0]*buffer_size, color='lime')[0] for i in range(n_channels)]
for ax in axes:
    ax.set_ylim([-128, 128])

try:
    while plt.fignum_exists(fig.number):
        for i in range(n_channels):
            lines[i].set_ydata(list(data_buffer[i]))
        fig.canvas.draw_idle()
        fig.canvas.flush_events()
        time.sleep(0.03)
finally:
    m.disconnect()