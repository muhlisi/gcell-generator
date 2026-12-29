"""
name    :   create_gcell_bro_v2.py
dev     :   Imam Sibro Muhlisi - sibro.telco@gmail.com
desc    :   membuat gcell dari csv file dengan 
            beberapa kolom yang telah ditentukan namanya.
catatan :   radius dalam satuan KM
update : 
    V2_1 : 20250523 - tambahan generate gsite (perhatikan kolom)
"""

from shapely.geometry import Point, Polygon
import pandas as pd
import geopandas as gpd
import math
import tkinter as tk
from tkinter import filedialog
import os
from datetime import datetime
import warnings
from tqdm import tqdm
import sys
import re

warnings.filterwarnings("ignore")

def pilih_file():
    # Buka file dialog
    file_path = filedialog.askopenfilename(
        title="Pilih file CSV",
        filetypes=[("CSV Files", "*.csv")]
    )
    
    # return file dialog
    if file_path:
        return file_path
    else:
        return tidak_ada_file_dipilih

def sector(center, start_angle, end_angle, radius, steps=200):
    def polar_point(origin_point, angle,  distance):
        return [origin_point.x + math.sin(math.radians(angle)) * distance, origin_point.y + math.cos(math.radians(angle)) * distance]

    if start_angle > end_angle:
        start_angle = start_angle - 360
    else:
        pass
    step_angle_width = (end_angle-start_angle) / steps
    sector_width = (end_angle-start_angle) 
    segment_vertices = []

    segment_vertices.append(polar_point(center, 0,0))
    segment_vertices.append(polar_point(center, start_angle,radius))

    for z in range(1, steps):
        segment_vertices.append((polar_point(center, start_angle + z * step_angle_width,radius)))
    segment_vertices.append(polar_point(center, start_angle+sector_width,radius))
    segment_vertices.append(polar_point(center, 0,0))
    return Polygon(segment_vertices)

def main():
    start_time = datetime.now()

    # Bikin window Tkinter
    root = tk.Tk()
    root.withdraw()  # Sembunyikan window utama

    # pilih file csv
    path_csv = pilih_file()
    if path_csv == tidak_ada_file_dipilih:
        print(tidak_ada_file_dipilih)
        return sys.exit()

    # baca file csv
    gcell = pd.read_csv(path_csv, encoding_errors='ignore')
    gcell = gcell.drop_duplicates()
    gcell.columns = gcell.columns.str.lower()

    # cek kolom
    nama_kolom_diperlukan = ['long', 'lat', 'azimuth', 'beamwidth', 'radius']
    cek_kolom = [x for x in nama_kolom_diperlukan if x not in list(gcell.columns.values)]
    if cek_kolom:
        cek_kolom_string = ''
        for y in cek_kolom:
            cek_kolom_string += f"{y},"
        cek_kolom_string = cek_kolom_string[:-1]
        print(f"Kolom ini tidak ada di csv gcell : {cek_kolom_string}")
        return sys.exit()

    # untuk menyesuaikan radius dengan satuan m
    pengali = 9.05797/(10 ** 3)

    # buat gcell
    tqdm.pandas(desc="Membuat geometri gcell")
    gcell.loc[:, 'geometry'] = gcell.progress_apply(lambda x: (sector(Point(float(x['long']), float(x['lat'])), x['azimuth']-(x['beamwidth']/2), x['azimuth']+(x['beamwidth']/2), x['radius']*pengali)), axis=1)
    gcell_gpd = gpd.GeoDataFrame(gcell, crs='epsg:4326', geometry='geometry')

    # simpan gcell di folder output
    filename_csv = os.path.basename(path_csv)
    folder_path = os.path.dirname(path_csv)
    folder_path_output = folder_path + "/output"
    output_file = folder_path_output + "\\" + filename_csv[:-4] + "_hasil_"
    timestamp_ = datetime.now()

    # create folder if not exist
    os.makedirs(folder_path_output, exist_ok=True)

    # export debug
    gcell_gpd_error = gcell_gpd[
        gcell_gpd.geometry.isnull() |
        ~gcell_gpd.is_valid
    ]

    if not gcell_gpd_error.empty:
        jumlah_error = len(gcell_gpd_error)
        gcell_gpd_error.to_csv(output_file + "error_debug.csv", index=False)
        print(f"Ada {jumlah_error} geometri yang error (null atau invalid). Telah disimpan di {output_file + 'error_debug.csv'}.")

    # cleaning
    gcell_gpd = gcell_gpd[
        gcell_gpd.geometry.notnull() &
        gcell_gpd.is_valid
    ]

    # simpan
    filename_gcell_final = output_file + timestamp_.strftime("%f") + ".shp"
    gcell_gpd.to_file(filename_gcell_final)
    print("Berhasil simpan file GCELL.shp")

    # buat file gsite
    kolom_diperlukan_gsite = ['site_id', 'tech', 'lat', 'long', 'tp', 'nop', 'kabupaten']   # ubah sesuai yang dibutuhkan
    df_gsite = gcell_gpd.drop(columns="geometry")
    try:
        kolom_tersedia = [col for col in kolom_diperlukan_gsite if col in df_gsite.columns]
        df_gsite = df_gsite[kolom_tersedia]
        df_gsite = df_gsite.drop_duplicates().reset_index(drop=True)

        # save gsite csv
        filename_gsite = os.path.join(folder_path_output, "gsite.csv")
        if "gcell" in filename_gcell_final.lower():
            filename_gcell_ext_csv = os.path.splitext(filename_gcell_final)[0] + ".csv"
            filename_gsite = re.sub(r"gcell",
                                    "GSITE",
                                    filename_gcell_ext_csv,
                                    flags=re.IGNORECASE)
        df_gsite.to_csv(filename_gsite, index=False)
        print("Berhasil simpan gsite.csv")
    except:
        kolom_diperlukan_gsite_string = ", ".join(kolom_diperlukan_gsite)
        print(f"GSITE tidak bisa di-generate, file GCELL tidak mengandung kolom-kolom ini:\n{kolom_diperlukan_gsite_string}")

    # buka folder output
    os.startfile(folder_path_output)

    return start_time

def hitung_durasi(start_time):
    end_time = datetime.now()
    total_seconds = int((end_time - start_time).total_seconds())
    jam = total_seconds // 3600
    menit = (total_seconds % 3600) // 60
    detik = total_seconds % 60
    print(f"Proses selesai dalam waktu: {jam} jam, {menit} menit, {detik} detik")

if __name__ == "__main__":
    tidak_ada_file_dipilih = "Tidak ada file dipilih."
    start_time_ = main()
    hitung_durasi(start_time=start_time_)