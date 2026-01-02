import streamlit as st
import simpy
import random
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from statistics import mean

# Konfigurasi halaman
st.set_page_config(
    page_title="Simulasi Drive-Thru dengan SimPy",
    page_icon="🚗",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
    <style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1E88E5;
        text-align: center;
        margin-bottom: 1rem;
    }
    .sub-header {
        font-size: 1.2rem;
        color: #424242;
        text-align: center;
        margin-bottom: 2rem;
    }
    .metric-card {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #1E88E5;
    }
    .success-box {
        background-color: #d4edda;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #28a745;
        margin: 1rem 0;
    }
    .warning-box {
        background-color: #fff3cd;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #ffc107;
        margin: 1rem 0;
    }
    </style>
""", unsafe_allow_html=True)

# Header
st.markdown('<div class="main-header">🚗 Simulasi Drive-Thru Restaurant dengan SimPy</div>', unsafe_allow_html=True)
st.markdown('<div class="sub-header">Tugas Akhir 14 - Pemodelan dan Simulasi</div>', unsafe_allow_html=True)

# Sidebar - Parameter Input
st.sidebar.header("⚙️ Pengaturan Simulasi")
st.sidebar.markdown("---")

# Parameter Simulasi
st.sidebar.subheader("📊 Parameter Dasar")
SIM_TIME = st.sidebar.slider(
    "Durasi Simulasi (menit)",
    min_value=60,
    max_value=960,
    value=480,
    step=60,
    help="Total waktu simulasi dalam menit (1 jam = 60 menit)"
)

MEAN_INTERARRIVAL = st.sidebar.slider(
    "Rata-rata Jarak Kedatangan (menit)",
    min_value=1.0,
    max_value=10.0,
    value=3.0,
    step=0.5,
    help="Rata-rata waktu antara kedatangan pelanggan"
)

st.sidebar.markdown("---")
st.sidebar.subheader("⏱️ Waktu Pelayanan")

MIN_SERVICE_TIME = st.sidebar.slider(
    "Waktu Pelayanan Minimum (menit)",
    min_value=1,
    max_value=5,
    value=2,
    step=1
)

MAX_SERVICE_TIME = st.sidebar.slider(
    "Waktu Pelayanan Maksimum (menit)",
    min_value=MIN_SERVICE_TIME + 1,
    max_value=15,
    value=7,
    step=1
)

st.sidebar.markdown("---")
st.sidebar.subheader("👥 Jumlah Kasir")

NUM_CASHIERS_A = st.sidebar.number_input(
    "Skenario A (Baseline)",
    min_value=1,
    max_value=5,
    value=1,
    step=1,
    help="Jumlah kasir untuk kondisi saat ini"
)

NUM_CASHIERS_B = st.sidebar.number_input(
    "Skenario B (Perbaikan)",
    min_value=1,
    max_value=5,
    value=2,
    step=1,
    help="Jumlah kasir untuk skenario perbaikan"
)

RANDOM_SEED = st.sidebar.number_input(
    "Random Seed",
    min_value=1,
    max_value=999,
    value=42,
    help="Untuk hasil yang dapat direproduksi"
)

# Class untuk Sistem Drive-Thru
class DriveThruSystem:
    """Class untuk memodelkan sistem Drive-Thru"""
    
    def __init__(self, env, num_cashiers):
        self.env = env
        self.cashier = simpy.Resource(env, capacity=num_cashiers)
        self.records = []
        self.customer_count = 0
        
    def serve_customer(self, customer_id, arrival_time):
        """Proses pelayanan pelanggan"""
        wait_start = self.env.now
        
        with self.cashier.request() as request:
            yield request
            
            service_start = self.env.now
            waiting_time = service_start - arrival_time
            
            service_duration = random.uniform(MIN_SERVICE_TIME, MAX_SERVICE_TIME)
            yield self.env.timeout(service_duration)
            
            finish_time = self.env.now
            system_time = finish_time - arrival_time
            
            self.records.append({
                'customer_id': customer_id,
                'arrival_time': arrival_time,
                'service_start': service_start,
                'finish_time': finish_time,
                'waiting_time': waiting_time,
                'service_duration': service_duration,
                'system_time': system_time
            })

def customer_generator(env, drive_thru):
    """Generator kedatangan pelanggan"""
    customer_id = 0
    while True:
        customer_id += 1
        arrival_time = env.now
        
        env.process(drive_thru.serve_customer(customer_id, arrival_time))
        
        interarrival = random.expovariate(1.0 / MEAN_INTERARRIVAL)
        yield env.timeout(interarrival)

def run_simulation(num_cashiers, seed):
    """Fungsi untuk menjalankan simulasi"""
    random.seed(seed)
    env = simpy.Environment()
    drive_thru = DriveThruSystem(env, num_cashiers)
    
    env.process(customer_generator(env, drive_thru))
    env.run(until=SIM_TIME)
    
    df = pd.DataFrame(drive_thru.records)
    return df

# Tombol untuk menjalankan simulasi
st.sidebar.markdown("---")
run_button = st.sidebar.button("▶️ JALANKAN SIMULASI", type="primary", use_container_width=True)

if run_button:
    # Progress bar
    progress_bar = st.progress(0)
    status_text = st.empty()
    
    # Simulasi Skenario A
    status_text.text("⏳ Menjalankan Skenario A...")
    progress_bar.progress(25)
    df_a = run_simulation(NUM_CASHIERS_A, RANDOM_SEED)
    
    # Simulasi Skenario B
    status_text.text("⏳ Menjalankan Skenario B...")
    progress_bar.progress(50)
    df_b = run_simulation(NUM_CASHIERS_B, RANDOM_SEED)
    
    progress_bar.progress(75)
    status_text.text("📊 Memproses hasil...")
    
    # Hitung statistik
    avg_wait_a = df_a['waiting_time'].mean()
    max_wait_a = df_a['waiting_time'].max()
    avg_system_a = df_a['system_time'].mean()
    
    avg_wait_b = df_b['waiting_time'].mean()
    max_wait_b = df_b['waiting_time'].max()
    avg_system_b = df_b['system_time'].mean()
    
    progress_bar.progress(100)
    status_text.text("✅ Simulasi selesai!")
    
    # Hapus progress setelah selesai
    import time
    time.sleep(1)
    progress_bar.empty()
    status_text.empty()
    
    # Tampilkan hasil
    st.markdown("---")
    st.markdown("## 📈 Hasil Simulasi")
    
    # Summary Cards
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.markdown('<div class="metric-card">', unsafe_allow_html=True)
        st.metric(
            "Durasi Simulasi",
            f"{SIM_TIME} menit",
            f"{SIM_TIME/60:.1f} jam"
        )
        st.markdown('</div>', unsafe_allow_html=True)
    
    with col2:
        st.markdown('<div class="metric-card">', unsafe_allow_html=True)
        st.metric(
            "Pelanggan Dilayani (A)",
            f"{len(df_a)} pelanggan",
            f"{NUM_CASHIERS_A} kasir"
        )
        st.markdown('</div>', unsafe_allow_html=True)
    
    with col3:
        st.markdown('<div class="metric-card">', unsafe_allow_html=True)
        st.metric(
            "Pelanggan Dilayani (B)",
            f"{len(df_b)} pelanggan",
            f"{NUM_CASHIERS_B} kasir"
        )
        st.markdown('</div>', unsafe_allow_html=True)
    
    st.markdown("---")
    
    # Tabs untuk organisasi konten
    tab1, tab2, tab3, tab4 = st.tabs([
        "📊 Perbandingan", 
        "📉 Skenario A", 
        "📈 Skenario B", 
        "📋 Data Detail"
    ])
    
    with tab1:
        st.subheader("📊 Perbandingan Skenario A vs B")
        
        # Metrics Comparison
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("### Skenario A (Baseline)")
            st.metric("Jumlah Kasir", NUM_CASHIERS_A)
            st.metric("Rata-rata Waktu Tunggu", f"{avg_wait_a:.2f} menit")
            st.metric("Waktu Tunggu Maksimum", f"{max_wait_a:.2f} menit")
            st.metric("Rata-rata Waktu di Sistem", f"{avg_system_a:.2f} menit")
        
        with col2:
            st.markdown("### Skenario B (Perbaikan)")
            improvement_wait = ((avg_wait_a - avg_wait_b) / avg_wait_a * 100) if avg_wait_a > 0 else 0
            improvement_system = ((avg_system_a - avg_system_b) / avg_system_a * 100) if avg_system_a > 0 else 0
            
            st.metric("Jumlah Kasir", NUM_CASHIERS_B)
            st.metric(
                "Rata-rata Waktu Tunggu", 
                f"{avg_wait_b:.2f} menit",
                f"-{improvement_wait:.1f}%",
                delta_color="inverse"
            )
            st.metric(
                "Waktu Tunggu Maksimum", 
                f"{max_wait_b:.2f} menit",
                f"-{((max_wait_a - max_wait_b) / max_wait_a * 100):.1f}%",
                delta_color="inverse"
            )
            st.metric(
                "Rata-rata Waktu di Sistem", 
                f"{avg_system_b:.2f} menit",
                f"-{improvement_system:.1f}%",
                delta_color="inverse"
            )
        
        # Tabel Perbandingan
        st.markdown("### 📋 Tabel Perbandingan Lengkap")
        comparison_data = {
            'Metrik': [
                'Jumlah Pelanggan Dilayani',
                'Rata-rata Waktu Tunggu (menit)',
                'Waktu Tunggu Maksimum (menit)',
                'Rata-rata Waktu di Sistem (menit)',
                'Standar Deviasi Waktu Tunggu'
            ],
            'Skenario A': [
                len(df_a),
                round(avg_wait_a, 2),
                round(max_wait_a, 2),
                round(avg_system_a, 2),
                round(df_a['waiting_time'].std(), 2)
            ],
            'Skenario B': [
                len(df_b),
                round(avg_wait_b, 2),
                round(max_wait_b, 2),
                round(avg_system_b, 2),
                round(df_b['waiting_time'].std(), 2)
            ]
        }
        
        df_comparison = pd.DataFrame(comparison_data)
        df_comparison['Perbaikan (%)'] = [
            f"{((len(df_b) - len(df_a)) / len(df_a) * 100):.1f}%" if len(df_a) > 0 else "0%",
            f"{improvement_wait:.1f}%",
            f"{((max_wait_a - max_wait_b) / max_wait_a * 100):.1f}%" if max_wait_a > 0 else "0%",
            f"{improvement_system:.1f}%",
            f"{((df_a['waiting_time'].std() - df_b['waiting_time'].std()) / df_a['waiting_time'].std() * 100):.1f}%" if df_a['waiting_time'].std() > 0 else "0%"
        ]
        
        st.dataframe(df_comparison, use_container_width=True)
        
        # Visualisasi Perbandingan
        st.markdown("### 📊 Visualisasi Perbandingan")
        
        fig, axes = plt.subplots(2, 2, figsize=(14, 10))
        
        # 1. Histogram Waktu Tunggu
        axes[0, 0].hist(df_a['waiting_time'], bins=20, alpha=0.6, color='salmon', 
                        edgecolor='black', label=f'Skenario A ({NUM_CASHIERS_A} kasir)')
        axes[0, 0].hist(df_b['waiting_time'], bins=20, alpha=0.6, color='lightblue', 
                        edgecolor='black', label=f'Skenario B ({NUM_CASHIERS_B} kasir)')
        axes[0, 0].axvline(avg_wait_a, color='red', linestyle='--', linewidth=2, alpha=0.7)
        axes[0, 0].axvline(avg_wait_b, color='blue', linestyle='--', linewidth=2, alpha=0.7)
        axes[0, 0].set_title('Distribusi Waktu Tunggu', fontsize=12, fontweight='bold')
        axes[0, 0].set_xlabel('Waktu Tunggu (menit)')
        axes[0, 0].set_ylabel('Frekuensi')
        axes[0, 0].legend()
        axes[0, 0].grid(axis='y', alpha=0.3)
        
        # 2. Line Chart Waktu Tunggu
        axes[0, 1].plot(df_a['customer_id'], df_a['waiting_time'], 
                        linewidth=1.5, label=f'Skenario A ({NUM_CASHIERS_A} kasir)', 
                        color='salmon', alpha=0.7)
        axes[0, 1].plot(df_b['customer_id'], df_b['waiting_time'], 
                        linewidth=1.5, label=f'Skenario B ({NUM_CASHIERS_B} kasir)', 
                        color='lightblue', alpha=0.7)
        axes[0, 1].set_title('Waktu Tunggu Sepanjang Simulasi', fontsize=12, fontweight='bold')
        axes[0, 1].set_xlabel('Pelanggan ke-')
        axes[0, 1].set_ylabel('Waktu Tunggu (menit)')
        axes[0, 1].legend()
        axes[0, 1].grid(True, alpha=0.3)
        
        # 3. Boxplot Perbandingan
        data_wait = [df_a['waiting_time'], df_b['waiting_time']]
        bp = axes[1, 0].boxplot(data_wait, labels=[f'{NUM_CASHIERS_A} Kasir', f'{NUM_CASHIERS_B} Kasir'], 
                                 patch_artist=True)
        bp['boxes'][0].set_facecolor('salmon')
        bp['boxes'][1].set_facecolor('lightblue')
        axes[1, 0].set_title('Boxplot Waktu Tunggu', fontsize=12, fontweight='bold')
        axes[1, 0].set_ylabel('Waktu Tunggu (menit)')
        axes[1, 0].grid(axis='y', alpha=0.3)
        
        # 4. Bar Chart Metrik Utama
        metrics = ['Avg Wait', 'Max Wait', 'Avg System']
        values_a = [avg_wait_a, max_wait_a, avg_system_a]
        values_b = [avg_wait_b, max_wait_b, avg_system_b]
        
        x = np.arange(len(metrics))
        width = 0.35
        
        axes[1, 1].bar(x - width/2, values_a, width, label=f'Skenario A ({NUM_CASHIERS_A} kasir)', 
                       color='salmon', alpha=0.7)
        axes[1, 1].bar(x + width/2, values_b, width, label=f'Skenario B ({NUM_CASHIERS_B} kasir)', 
                       color='lightblue', alpha=0.7)
        axes[1, 1].set_title('Perbandingan Metrik Utama', fontsize=12, fontweight='bold')
        axes[1, 1].set_ylabel('Waktu (menit)')
        axes[1, 1].set_xticks(x)
        axes[1, 1].set_xticklabels(metrics)
        axes[1, 1].legend()
        axes[1, 1].grid(axis='y', alpha=0.3)
        
        plt.tight_layout()
        st.pyplot(fig)
        
        # Kesimpulan
        st.markdown("### 💡 Kesimpulan dan Rekomendasi")
        
        if improvement_wait > 30:
            st.markdown(f"""
            <div class="success-box">
            <h4>✅ SANGAT DIREKOMENDASIKAN</h4>
            <ul>
                <li>Penambahan kasir dari {NUM_CASHIERS_A} menjadi {NUM_CASHIERS_B} menghasilkan perbaikan signifikan</li>
                <li>Waktu tunggu berkurang sebesar <strong>{improvement_wait:.1f}%</strong></li>
                <li>Total waktu di sistem berkurang sebesar <strong>{improvement_system:.1f}%</strong></li>
                <li>Peningkatan kepuasan pelanggan yang substantial</li>
            </ul>
            </div>
            """, unsafe_allow_html=True)
        elif improvement_wait > 15:
            st.markdown(f"""
            <div class="warning-box">
            <h4>⚠️ DIREKOMENDASIKAN (dengan evaluasi)</h4>
            <ul>
                <li>Perbaikan moderat: waktu tunggu berkurang {improvement_wait:.1f}%</li>
                <li>Pertimbangkan penambahan kasir pada jam sibuk saja</li>
                <li>Evaluasi cost-benefit untuk operasional penuh waktu</li>
                <li>Analisis lebih lanjut terhadap pola kedatangan pelanggan</li>
            </ul>
            </div>
            """, unsafe_allow_html=True)
        else:
            st.info(f"ℹ️ Perbaikan minimal ({improvement_wait:.1f}%). Pertimbangkan solusi alternatif seperti optimasi proses.")
    
    with tab2:
        st.subheader(f"📉 Analisis Skenario A ({NUM_CASHIERS_A} Kasir)")
        
        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Total Pelanggan", len(df_a))
        col2.metric("Avg Waktu Tunggu", f"{avg_wait_a:.2f} min")
        col3.metric("Max Waktu Tunggu", f"{max_wait_a:.2f} min")
        col4.metric("Avg Waktu Sistem", f"{avg_system_a:.2f} min")
        
        # Visualisasi Skenario A
        fig_a, axes_a = plt.subplots(1, 2, figsize=(14, 5))
        
        axes_a[0].hist(df_a['waiting_time'], bins=20, edgecolor='black', 
                       color='salmon', alpha=0.7)
        axes_a[0].axvline(avg_wait_a, color='red', linestyle='--', linewidth=2, 
                          label=f'Mean: {avg_wait_a:.2f}')
        axes_a[0].set_title('Distribusi Waktu Tunggu', fontweight='bold')
        axes_a[0].set_xlabel('Waktu Tunggu (menit)')
        axes_a[0].set_ylabel('Frekuensi')
        axes_a[0].legend()
        axes_a[0].grid(axis='y', alpha=0.3)
        
        axes_a[1].plot(df_a['customer_id'], df_a['waiting_time'], 
                       marker='o', markersize=3, linewidth=1, color='salmon')
        axes_a[1].axhline(avg_wait_a, color='red', linestyle='--', linewidth=2, alpha=0.5)
        axes_a[1].set_title('Waktu Tunggu per Pelanggan', fontweight='bold')
        axes_a[1].set_xlabel('Pelanggan ke-')
        axes_a[1].set_ylabel('Waktu Tunggu (menit)')
        axes_a[1].grid(True, alpha=0.3)
        
        plt.tight_layout()
        st.pyplot(fig_a)
        
        # Statistik Detail
        st.markdown("#### 📊 Statistik Detail")
        col1, col2 = st.columns(2)
        
        with col1:
            st.write("**Waktu Tunggu:**")
            st.write(df_a['waiting_time'].describe())
        
        with col2:
            st.write("**Waktu di Sistem:**")
            st.write(df_a['system_time'].describe())
    
    with tab3:
        st.subheader(f"📈 Analisis Skenario B ({NUM_CASHIERS_B} Kasir)")
        
        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Total Pelanggan", len(df_b))
        col2.metric("Avg Waktu Tunggu", f"{avg_wait_b:.2f} min")
        col3.metric("Max Waktu Tunggu", f"{max_wait_b:.2f} min")
        col4.metric("Avg Waktu Sistem", f"{avg_system_b:.2f} min")
        
        # Visualisasi Skenario B
        fig_b, axes_b = plt.subplots(1, 2, figsize=(14, 5))
        
        axes_b[0].hist(df_b['waiting_time'], bins=20, edgecolor='black', 
                       color='lightblue', alpha=0.7)
        axes_b[0].axvline(avg_wait_b, color='blue', linestyle='--', linewidth=2, 
                          label=f'Mean: {avg_wait_b:.2f}')
        axes_b[0].set_title('Distribusi Waktu Tunggu', fontweight='bold')
        axes_b[0].set_xlabel('Waktu Tunggu (menit)')
        axes_b[0].set_ylabel('Frekuensi')
        axes_b[0].legend()
        axes_b[0].grid(axis='y', alpha=0.3)
        
        axes_b[1].plot(df_b['customer_id'], df_b['waiting_time'], 
                       marker='s', markersize=3, linewidth=1, color='lightblue')
        axes_b[1].axhline(avg_wait_b, color='blue', linestyle='--', linewidth=2, alpha=0.5)
        axes_b[1].set_title('Waktu Tunggu per Pelanggan', fontweight='bold')
        axes_b[1].set_xlabel('Pelanggan ke-')
        axes_b[1].set_ylabel('Waktu Tunggu (menit)')
        axes_b[1].grid(True, alpha=0.3)
        
        plt.tight_layout()
        st.pyplot(fig_b)
        
        # Statistik Detail
        st.markdown("#### 📊 Statistik Detail")
        col1, col2 = st.columns(2)
        
        with col1:
            st.write("**Waktu Tunggu:**")
            st.write(df_b['waiting_time'].describe())
        
        with col2:
            st.write("**Waktu di Sistem:**")
            st.write(df_b['system_time'].describe())
    
    with tab4:
        st.subheader("📋 Data Detail Simulasi")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown(f"#### Skenario A ({NUM_CASHIERS_A} Kasir)")
            st.dataframe(df_a.head(20), use_container_width=True)
            
            csv_a = df_a.to_csv(index=False).encode('utf-8')
            st.download_button(
                label="📥 Download Data Skenario A (CSV)",
                data=csv_a,
                file_name="skenario_a_data.csv",
                mime="text/csv"
            )
        
        with col2:
            st.markdown(f"#### Skenario B ({NUM_CASHIERS_B} Kasir)")
            st.dataframe(df_b.head(20), use_container_width=True)
            
            csv_b = df_b.to_csv(index=False).encode('utf-8')
            st.download_button(
                label="📥 Download Data Skenario B (CSV)",
                data=csv_b,
                file_name="skenario_b_data.csv",
                mime="text/csv"
            )

else:
    # Tampilan awal sebelum simulasi dijalankan
    st.info("👈 Atur parameter simulasi di sidebar, kemudian klik tombol **JALANKAN SIMULASI**")
    
    st.markdown("---")
    st.markdown("## 📖 Tentang Aplikasi")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("""
        ### 🎯 Tujuan
        Aplikasi ini mensimulasikan sistem antrean drive-thru restaurant menggunakan 
        **Discrete-Event Simulation (DES)** dengan library **SimPy**.
        
        ### 🔧 Fitur Utama
        - ⚙️ Parameter simulasi yang dapat disesuaikan
        - 📊 Perbandingan 2 skenario (baseline vs perbaikan)
        - 📈 Visualisasi data interaktif
        - 💾 Export data hasil simulasi
        - 💡 Rekomendasi berbasis analisis
        """)
    
    with col2:
        st.markdown("""
        ### 📊 Metrik Evaluasi
        - **Waktu Tunggu**: Lama pelanggan menunggu sebelum dilayani
        - **Waktu di Sistem**: Total waktu dari datang hingga selesai
        - **Throughput**: Jumlah pelanggan yang dapat dilayani
        - **Utilisasi**: Tingkat kesibukan kasir
        
        ### 🎓 Studi Kasus
        Simulasi ini cocok untuk:
        - Drive-thru restaurant
        - Bank/ATM
        - Loket pelayanan
        - Sistem antrean lainnya
        """)
    
    st.markdown("---")
    st.markdown("""
    ### 📚 Cara Menggunakan
    1. **Atur Parameter** di sidebar:
       - Durasi simulasi (berapa lama sistem berjalan)
       - Pola kedatangan pelanggan
       - Waktu pelayanan
       - Jumlah kasir untuk setiap skenario
    
    2. **Jalankan Simulasi** dengan klik tombol di sidebar
    
    3. **Analisis Hasil**:
       - Tab **Perbandingan**: Lihat perbedaan kedua skenario
       - Tab **Skenario A/B**: Analisis detail per skenario
       - Tab **Data Detail**: Lihat dan download data mentah
    
    4. **Evaluasi Rekomendasi** untuk pengambilan keputusan
    """)

# Footer
st.markdown("---")
st.markdown("""
    <div style='text-align: center; color: #666; padding: 1rem;'>
        <p><strong>Tugas Akhir 14 - Pemodelan dan Simulasi</strong></p>
        <p>Simulasi Sistem Logistik dengan SimPy | Discrete-Event Simulation</p>
    </div>
""", unsafe_allow_html=True)