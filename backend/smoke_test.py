import onnx
from onnx import helper, TensorProto
import onnxruntime as ort
import numpy as np
import time
import os

# Buat model ONNX sederhana: output = input * 2.0
X = helper.make_tensor_value_info('input', TensorProto.FLOAT, [1, 3, 224, 224])
Y = helper.make_tensor_value_info('output', TensorProto.FLOAT, [1, 3, 224, 224])
two = helper.make_tensor('two', TensorProto.FLOAT, [1], [2.0])
node = helper.make_node('Mul', ['input', 'two'], ['output'])
graph = helper.make_graph([node], 'test_graph', [X], [Y], [two])
model = helper.make_model(graph)
# Hapus opset default dan gunakan opset stabil 13
while len(model.opset_import) > 0:
    model.opset_import.pop()
model.opset_import.add().CopyFrom(helper.make_opsetid('', 13))
onnx.checker.check_model(model)
model_path = 'test_simple.onnx'
onnx.save(model, model_path)
print(f'Model ONNX sederhana dibuat: {model_path}')

data = np.random.randn(1, 3, 224, 224).astype(np.float32)

results = {}
for provider in ['CUDAExecutionProvider', 'CPUExecutionProvider']:
    print(f'\n=== Menguji {provider} ===')
    try:
        sess = ort.InferenceSession(model_path, providers=[provider])
        active = sess.get_providers()
        print(f'Providers aktif: {active}')

        # Warmup
        for _ in range(3):
            sess.run(None, {'input': data})

        # Timed inference (10 runs)
        times = []
        for _ in range(10):
            start = time.perf_counter()
            result = sess.run(None, {'input': data})
            elapsed = (time.perf_counter() - start) * 1000
            times.append(elapsed)

        print(f'Hasil inference: shape={result[0].shape}, nilai pertama={result[0].flatten()[0]:.4f}')
        print(f'Waktu rata-rata: {sum(times)/len(times):.3f} ms (min={min(times):.3f}, max={max(times):.3f})')
        print(f'Status: BERHASIL')
        results[provider] = {
            'status': 'BERHASIL',
            'active_providers': active,
            'avg_ms': sum(times) / len(times),
            'min_ms': min(times),
            'max_ms': max(times),
        }
    except Exception as e:
        print(f'Error: {type(e).__name__}: {e}')
        print(f'Status: GAGAL')
        results[provider] = {
            'status': 'GAGAL',
            'error': f'{type(e).__name__}: {e}',
        }

# Bersihkan
os.remove(model_path)
print(f'\nFile model uji dihapus: {model_path}')

# Ringkasan
print('\n===== RINGKASAN SMOKE TEST =====')
for provider, r in results.items():
    print(f'{provider}: {r["status"]}')
    if r['status'] == 'BERHASIL':
        print(f'  Providers aktif: {r["active_providers"]}')
        print(f'  Waktu rata-rata: {r["avg_ms"]:.3f} ms')

# Verifikasi ekspektasi
cuda_ok = results.get('CUDAExecutionProvider', {}).get('status') == 'BERHASIL'
cpu_ok = results.get('CPUExecutionProvider', {}).get('status') == 'BERHASIL'

if cuda_ok and cpu_ok:
    print('\nHasil: SMOKE TEST LULUS (CUDA dan CPU berhasil)')
else:
    print('\nHasil: SMOKE TEST GAGAL')
    if not cuda_ok:
        print('  - CUDAExecutionProvider: GAGAL')
    if not cpu_ok:
        print('  - CPUExecutionProvider: GAGAL')