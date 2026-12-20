# -*- coding: utf-8 -*-
# tahap build2.py: Lakukan pasca-pemrosesan lapisan (layer_ops di char.json) setelah rambut (layer_cut_top, hat_parts, layer_order, dll.).
# Bagian sebelum rambut dan cara penulisan layer_ops adalah s70_layer_ops.py. Isi prosesnya adalah build/ops/<名前>.py
# build2.py dijalankan secara berurutan di lokasi bernama sama (global) dengan tahapan lainnya (tidak berjalan secara independen di sini).

run_layer_ops_(LAYER_OPS_POST)
