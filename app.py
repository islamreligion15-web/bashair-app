import streamlit as st
from supabase import create_client, Client
import datetime
import base64

# 1. إعدادات الاتصال بالسيرفر السحابي لشركة بشائر الجنوب
SUPABASE_URL = "https://tdgikkefleplrdmnoujz.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6InRkZ2lra2VmbGVwbHJkbW5vdWp6Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3ODE3MzA4OTYsImV4cCI6MjA5NzMwNjg5Nn0.ks0DKrq-_37EK-4h2qBeLegz2VOhjN6mlv70P-T4jsk"

try:
    supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)
except Exception as e:
    st.error(f"حدث خطأ أثناء الاتصال بالسيرفر: {e}")

st.set_page_config(page_title="شركة بشائر الجنوب - نظام الإدارة اللوجستية", layout="wide")

# هندسة التصميم والجماليات (CSS)
st.markdown("""
    <style>
    html, body, [data-testid="stAppViewContainer"], .main .block-container, [data-testid="stSidebar"] { 
        direction: RTL !important; 
        text-align: right !important; 
    }
    .main .block-container { max-width: 95% !important; padding-top: 2rem !important; }
    
    /* === تنسيق خطوط وألوان القائمة الجانبية بالكامل === */
    [data-testid="stSidebar"] { 
        background-color: #0F172A !important; 
        padding: 25px !important; 
    }
    [data-testid="stSidebar"] h2, 
    [data-testid="stSidebar"] p, 
    [data-testid="stSidebar"] label, 
    [data-testid="stSidebar"] span { 
        color: #FFFFFF !important; 
        font-size: 14pt !important; 
        font-weight: bold !important; 
        opacity: 1 !important;
    }
    [data-testid="stSidebar"] h2 { font-size: 18pt !important; text-align: center !important; }
    
    .stRadio>div { 
        background-color: #1E293B !important; 
        padding: 15px; 
        border-radius: 8px; 
        border: 2px solid #334155; 
    }
    .stRadio>div label p { 
        color: #FFFFFF !important; 
        font-size: 13pt !important; 
        font-weight: bold !important; 
    }
    
    h1 { font-size: 32pt !important; font-weight: 800 !important; color: #1E3A8A; text-align: right !important; }
    h2 { font-size: 22pt !important; font-weight: 700 !important; color: #1E3A8A; border-bottom: 3px solid #E2E8F0; padding-bottom: 8px; margin-top: 15px;}
    .metric-box { text-align: center !important; background: linear-gradient(135deg, #F8FAFC 0%, #F1F5F9 100%); padding: 20px; border-radius: 10px; border-right: 6px solid #1E3A8A; box-shadow: 0 4px 6px rgba(0,0,0,0.05); margin-bottom: 20px; }
    .metric-box h4 { font-size: 12pt !important; color: #475569 !important; font-weight: bold; margin-bottom: 8px; }
    .metric-box h3 { font-size: 20pt !important; color: #1E3A8A; font-weight: 850; margin: 0; }
    
    .stButton>button { font-size: 14pt !important; font-weight: bold !important; background-color: #1E3A8A !important; color: white !important; padding: 12px 24px !important; border-radius: 6px !important; width: 100% !important; }
    .stButton>button:hover { background-color: #172554 !important; }
    </style>
""", unsafe_allow_html=True)

# دالة مساعدة لتحويل الملفات إلى نص مشفر آمن وتخطي قيود السيرفر (RLS) بنجاح
def upload_document_to_supabase(file_object, driver_name, doc_type):
    try:
        file_bytes = file_object.read()
        base64_encoded = base64.b64encode(file_bytes).decode('utf-8')
        file_ext = file_object.name.split(".")[-1].lower()
        mime_type = "image/" + file_ext if file_ext != "pdf" else "application/pdf"
        return f"data:{mime_type};base64,{base64_encoded}"
    except Exception as ex:
        st.error(f"فشل ترحيل الملف السحابي: {ex}")
        return None

# جلب البيانات المركزية المشتركة من السيرفر السحابي
try:
    res = supabase.table("shipments").select("*").order("created_at", desc=True).execute()
    raw_data = res.data
    drivers_reg_res = supabase.table("drivers_registry").select("*").order("created_at", desc=True).execute()
    registered_drivers = drivers_reg_res.data
except Exception as e:
    raw_data, registered_drivers = [], []

# معالجة ذكية لفصل حالة الدفع عن بيان المادة لحماية قاعدة البيانات من الأخطاء ولإجراء الحسابات المالية بدقة
all_data = []
for r in raw_data:
    mat = r.get("material_type", "")
    p_status = "فاتورة غير مدفوعة."
    if " [فاتورة مدفوعة مسبقاً.]" in mat:
        mat = mat.replace(" [فاتورة مدفوعة مسبقاً.]", "")
        p_status = "فاتورة مدفوعة مسبقاً."
    elif " [فاتورة غير مدفوعة.]" in mat:
        mat = mat.replace(" [فاتورة غير مدفوعة.]", "")
        p_status = "فاتورة غير مدفوعة."
    
    r["clean_material"] = mat
    r["payment_status"] = p_status
    
    # حسابات الحقول المالية محلياً بدقة متناهية لتفادي الفراغات بالسيرفر
    qty = float(r.get("quantity", 0))
    p_price = float(r.get("purchase_price_per_unit", 0))
    s_price = float(r.get("selling_price_per_unit", 0))
    t_cost = float(r.get("transport_cost", 0))
    
    r["total_purchase"] = qty * p_price
    r["total_sales"] = qty * s_price
    r["calc_net_profit"] = r["total_sales"] - (r["total_purchase"] + t_cost)
    r["capital_invested"] = r["total_purchase"] + t_cost

    all_data.append(r)

shipments_data = [row for row in all_data if row.get("trip_status") != "تم التسليم."]
archived_data = [row for row in all_data if row.get("trip_status") == "تم التسليم."]
drivers_list = sorted(list(set([r.get('driver_name', '').strip() for r in all_data if r.get('driver_name')] + [d.get('driver_name', '').strip() for d in registered_drivers if d.get('driver_name')])))

if 'drivers_status_db' not in st.session_state:
    st.session_state['drivers_status_db'] = {}

user_role = st.sidebar.selectbox("🔑 اختر نوع الحساب للدخول:", ["🚚 بوابة السائقين الميدانية", "👨‍💼 لوحة الإدارة المركزية"])

# ====================================================================
# أولاً: بوابة السائقين الميدانية
# ====================================================================
if user_role == "🚚 بوابة السائقين الميدانية":
    driver_sub_page = st.sidebar.radio("انتقل داخل بوابة السائقين:", ["📋 عرض مهامي وتحديث حالتي", "📝 تسجيل سائق وشاحنة جديدة"])
    
    if driver_sub_page == "📋 عرض مهامي وتحديث حالتي":
        st.title("🚚 بوابة تتبع وتحديث المهام اليومية")
        if drivers_list:
            selected_driver = st.selectbox("👤 رجاءً، اختر اسمك من القائمة لاستعراض مهامك وفواتيرك:", drivers_list)
            current_state = st.session_state['drivers_status_db'].get(selected_driver, "متوفر")
            
            st.markdown(f"<div class='metric-box'><h4>وضعيّتك الحالية في النظام:</h4><h3>{current_state}</h3></div>", unsafe_allow_html=True)
            
            driver_new_state = st.selectbox("تحديث حالتك الحالية وإبلاغ الإدارة فوراً:", ["متوفر", "غير متوفر", "في الطابور", "في الطريق", "في طريق العودة"])
            if st.button("💾 تحديث وإبلاغ الإدارة"):
                st.session_state['drivers_status_db'][selected_driver] = driver_new_state
                st.success("✔️ تم تحديث وضعيتك الميدانية بنجاح.")
                st.rerun()
                
            st.write("---")
            st.subheader("🧾 الفواتير والمهام المرحلة إليك من الإدارة:")
            my_trips = [r for r in all_data if r.get('driver_name', '').strip() == selected_driver]
            if my_trips:
                table_my_html = """<table style="width:100%; border-collapse:collapse; direction:rtl; font-family:sans-serif;">
                <tr style="background-color:#1E3A8A; color:white;"><th style="padding:12px; text-align:right;">تاريخ الحركة</th><th style="padding:12px; text-align:right;">الزبون المستلم</th><th style="padding:12px; text-align:right;">المادة</th><th style="padding:12px; text-align:center;">رقم الشاحنة</th><th style="padding:12px; text-align:center;">الكمية</th><th style="padding:12px; text-align:left;">مستحقات النقل (لك)</th><th style="padding:12px; text-align:center;">حالة الحركة</th><th style="padding:12px; text-align:center;">حالة الدفع</th></tr>"""
                for r in my_trips:
                    t_date = r.get('trip_date', r.get('created_at', '')[:10])
                    table_my_html += f"<tr style='border-bottom:1px solid #E2E8F0;'><td style='padding:12px; color:#475569;'>{t_date}</td><td style='padding:12px; font-weight:bold; color:#0F172A;'>{r.get('customer_name','')}</td><td style='padding:12px; color:#0F172A;'>{r.get('clean_material','')}</td><td style='padding:12px; text-align:center; color:#0F172A;'>{r.get('truck_number','')}</td><td style='padding:12px; text-align:center; color:#1E3A8A; font-weight:bold;'>{r.get('quantity',0)}</td><td style='padding:12px; text-align:left; color:#16A34A; font-weight:bold;'>{float(r.get('transport_cost',0)):,.2f} د.ج</td><td style='padding:12px; text-align:center; color:#2563EB;'><b>{r.get('trip_status','')}</b></td><td style='padding:12px; text-align:center;'>{r['payment_status']}</td></tr>"
                table_my_html += "</table>"
                st.markdown(table_my_html, unsafe_allow_html=True)
            else: st.info("💡 لا توجد شحنات جارية مسجلة باسمك حالياً.")

    elif driver_sub_page == "📝 تسجيل سائق وشاحنة جديدة":
        st.title("📝 بوابة الانضمام والتسجيل الذاتي للسائقين")
        st.subheader("يرجى تعبئة البيانات ورفع الصور القانونية للوثائق لاعتمادك في أسطول الشركة")
        st.write("---")
        
        c_name, c_phone, c_truck = st.columns(3)
        with c_name: new_dr_name = st.text_input("اسم السائق الكامل (ثلاثي):")
        with c_phone: new_dr_phone = st.text_input("رقم هاتف السائق:")
        with c_truck: new_dr_truck = st.text_input("رقم لوحة الشاحنة:")
        
        st.write("")
        st.markdown("### 📸 إرفاق وتصوير الوثائق الرسمية المطلوبة قطعيّاً:")
        col_img1, col_img2 = st.columns(2)
        with col_img1:
            license_file = st.file_uploader("📥 ارفع أو صوّر [رخصة السياقة] (Permis de conduire)", type=["png", "jpg", "jpeg", "pdf"])
        with col_img2:
            gray_file = st.file_uploader("📥 ارفع أو صوّر [البطاقة الرمادية للشاحنة] (Carte Grise)", type=["png", "jpg", "jpeg", "pdf"])
            
        if st.button("🚀 إرسال البيانات والملفات للإدارة"):
            if new_dr_name and new_dr_truck and license_file and gray_file:
                with st.spinner("جاري معالجة المستندات وتأمين البيانات سحابياً..."):
                    url_license = upload_document_to_supabase(license_file, new_dr_name, "license")
                    url_gray = upload_document_to_supabase(gray_file, new_dr_name, "graycard")
                    
                    if url_license and url_gray:
                        db_data = {
                            "driver_name": new_dr_name,
                            "phone_number": new_dr_phone,
                            "truck_number": new_dr_truck,
                            "license_image_url": url_license,
                            "gray_card_url": url_gray
                        }
                        supabase.table("drivers_registry").insert(db_data).execute()
                        st.success("✔️ ممتاز! تم تسجيل بياناتك بنجاح، ورفع الوثائق الرسمية للإدارة للمراجعة.")
            else:
                st.error("⚠️ خطأ قانوني: يجب إدخال الأسماء وتصوير رخصة السياقة والالبطاقة الرمادية معاً.")

# ====================================================================
# ثانياً: لوحة الإدارة المركزية
# ====================================================================
elif user_role == "👨‍💼 لوحة الإدارة المركزية":
    admin_password = st.sidebar.text_input("🔑 أدخل الرمز السري للإدارة للوصول:", type="password")
    if admin_password == "1234":
        page = st.sidebar.radio(
            "تصفح أقسام الإدارة:",
            ["📊 لوحة التحكم الإحصائية الحاملة للسيولة", "📋 السجل المركزي النشط", "📝 تسجيل شحنة جديدة", "👥 كشف حسابات الزبائن", "➕ إضافة سائق جديد يدوياً", "📋 سجل السائقين المعتمدين", "🚚 إدارة وحالة السائقين", "⚙️ تعديل حالة الشحنة", "🧾 استخراج الفواتير الرسمية", "🗄️ أرشيف الشحنات المكتملة", "🗑️ حذف الشحنات"]
        )
        
        if page == "📊 لوحة التحكم الإحصائية الحاملة للسيولة":
            st.title("📊 لوحة الأداء المالي والميداني المركزي لشحنات الشركة")
            st.write("---")
            
            if all_data:
                total_trips_all = len(all_data)
                global_purchase = sum(r["total_purchase"] for r in all_data)
                global_transport = sum(float(r.get("transport_cost", 0)) for r in all_data)
                global_net_profit = sum(r["calc_net_profit"] for r in all_data)
                global_capital = sum(r["capital_invested"] for r in all_data)
                
                # تصحيح الخطأ المطبعي هنا في سطر 218 و 219 عن طريق ضبط الفواصل المفردة بالكامل
                liquidity_in_market = sum(float(r.get('total_invoice_amount', r['total_sales'])) for r in all_data if r["payment_status"] == "فاتورة غير مدفوعة.")
                liquidity_collected = sum(float(r.get('total_invoice_amount', r['total_sales'])) for r in all_data if r["payment_status"] == "فاتورة مدفوعة مسبقاً.")

                m_col1, m_col2, m_col3 = st.columns(3)
                m_col1.markdown(f"<div class='metric-box'><h4>💼 رأس المال العام المستثمر (المصنع + النقل)</h4><h3>{global_capital:,.2f} د.ج</h3></div>", unsafe_allow_html=True)
                m_col2.markdown(f"<div class='metric-box'><h4>📈 صافي الأرباح الإجمالية المحققة</h4><h3>{global_net_profit:,.2f} د.ج</h3></div>", unsafe_allow_html=True)
                m_col3.markdown(f"<div class='metric-box'><h4>🚚 إجمالي رحلات أسطول الشركة</h4><h3>{total_trips_all} رحلة مفرغة</h3></div>", unsafe_allow_html=True)
                
                m_col4, m_col5, m_col6 = st.columns(3)
                m_col4.markdown(f"<div class='metric-box'><h4>🏗️ إجمالي تكاليف الشراء من المصانع</h4><h3>{global_purchase:,.2f} د.ج</h3></div>", unsafe_allow_html=True)
                m_col5.markdown(f"<div class='metric-box'><h4>🛣️ إجمالي أموال النقل المصروفة للسائقين</h4><h3>{global_transport:,.2f} د.ج</h3></div>", unsafe_allow_html=True)
                m_col6.markdown(f"<div class='metric-box'><h4>⚠️ السيولة المعلقة في السوق (ديون على الزبائن)</h4><h3 style='color:#DC2626 !important;'>{liquidity_in_market:,.2f} د.ج</h3></div>", unsafe_allow_html=True)
                
                st.write("---")
                st.subheader("📋 تفكيك وتحليل البيانات التفصيلية لكل مادة بضاعة:")
                
                material_summary = {}
                for r in all_data:
                    m_name = r["clean_material"].strip() if r["clean_material"] else "غير مصنف"
                    if m_name not in material_summary:
                        material_summary[m_name] = {"count": 0, "qty": 0.0, "purchase": 0.0, "transport": 0.0, "profit": 0.0, "capital": 0.0}
                    
                    material_summary[m_name]["count"] += 1
                    material_summary[m_name]["qty"] += float(r.get("quantity", 0))
                    material_summary[m_name]["purchase"] += r["total_purchase"]
                    material_summary[m_name]["transport"] += float(r.get("transport_cost", 0))
                    material_summary[m_name]["profit"] += r["calc_net_profit"]
                    material_summary[m_name]["capital"] += r["capital_invested"]
                
                table_dashboard_html = """<table style="width:100%; border-collapse:collapse; direction:rtl; font-family:sans-serif; border:2px solid #1E3A8A; box-shadow: 0 4px 6px rgba(0,0,0,0.05);">
                <tr style="background-color:#1E3A8A; color:white; font-size:12pt;">
                    <th style="padding:14px; text-align:right;">بيان المادة البستانية/التجارية</th>
                    <th style="padding:14px; text-align:center;">عدد الشحنات</th>
                    <th style="padding:14px; text-align:center;">إجمالي الكمية</th>
                    <th style="padding:14px; text-align:left;">تكلفة الشراء (المصنع)</th>
                    <th style="padding:14px; text-align:left;">تكلفة النقل العام</th>
                    <th style="padding:14px; text-align:left;">رأس المال المستثمر بها</th>
                    <th style="padding:14px; text-align:left;">صافي أرباح المادة</th>
                </tr>"""
                
                for mat_key, summary in material_summary.items():
                    table_dashboard_html += f"""<tr style="border-bottom:1px solid #CBD5E1; font-size:11pt; background-color: #FFFFFF;">
                        <td style="padding:14px; font-weight:bold; color:#0F172A;">{mat_key}</td>
                        <td style="padding:14px; text-align:center; font-weight:bold; color:#1E3A8A;">{summary['count']} شحنة</td>
                        <td style="padding:14px; text-align:center; font-weight:bold; color:#475569;">{summary['qty']:,.2f}</td>
                        <td style="padding:14px; text-align:left; color:#0F172A;">{summary['purchase']:,.2f} د.ج</td>
                        <td style="padding:14px; text-align:left; color:#0F172A;">{summary['transport']:,.2f} د.ج</td>
                        <td style="padding:14px; text-align:left; color:#1E3A8A; font-weight:bold;">{summary['capital']:,.2f} د.ج</td>
                        <td style="padding:14px; text-align:left; color:#16A34A; font-weight:bold;">{summary['profit']:,.2f} د.ج</td>
                    </tr>"""
                table_dashboard_html += "</table>"
                st.markdown(table_dashboard_html, unsafe_allow_html=True)
            else:
                st.info("💡 لا توجد أي بيانات شحنات بالسيرفر حالياً لاستخراج الميزانية العمومية ورأس المال.")

        elif page == "📋 السجل المركزي النشط":
            st.title("🦅 السجل المركزي للشحنات الجارية")
            if shipments_data:
                table_html = """<table style="width:100%; border-collapse:collapse; direction:rtl; font-family:sans-serif; border:1px solid #CBD5E1;">
                <tr style="background-color:#1E3A8A; color:white;"><th style="padding:12px; text-align:right;">تاريخ الحركة</th><th style="padding:12px; text-align:right;">الزبون المستلم</th><th style="padding:12px; text-align:right;">المادة</th><th style="padding:12px; text-align:right;">السائق المكلف</th><th style="padding:12px; text-align:center;">الكمية</th><th style="padding:12px; text-align:left;">حساب الزبون الصافي</th><th style="padding:12px; text-align:center;">وضعية الحركة</th><th style="padding:12px; text-align:center;">حالة الدفع</th></tr>"""
                for r in shipments_data:
                    t_date = r.get('trip_date', r.get('created_at', '')[:10])
                    table_html += f"<tr style='border-bottom:1px solid #E2E8F0;'><td style='padding:12px; color:#475569;'>{t_date}</td><td style='padding:12px; font-weight:bold; color:#0F172A;'>{r.get('customer_name','')}</td><td style='padding:12px; color:#0F172A;'>{r['clean_material']}</td><td style='padding:12px; color:#0F172A;'>{r.get('driver_name','')}</td><td style='padding:12px; text-align:center; color:#1E3A8A; font-weight:bold;'>{float(r.get('quantity',0)):,.2f}</td><td style='padding:12px; text-align:left; color:#0F172A; font-weight:bold;'>{float(r.get('total_invoice_amount',r['total_sales'])):,.2f} د.ج</td><td style='padding:12px; text-align:center; color:#1E3A8A;'><b>{r.get('trip_status','')}</b></td><td style='padding:12px; text-align:center;'><b>{r['payment_status']}</b></td></tr>"
                table_html += "</table>"
                st.markdown(table_html, unsafe_allow_html=True)
            else: st.info("💡 لا توجد شحنات نشطة حالياً.")

        elif page == "📝 تسجيل شحنة جديدة":
            st.title("📝 تسجيل شحنة جديدة وتحديد طريقة الدفع")
            customer_name = st.text_input("اسم الزبون / العميل المستلم")
            material_type = st.text_input("بيان مادة البضاعة (إسمنت, آجر...)")
            driver_name = st.selectbox("السائق المكلف بالرحلة:", drivers_list if drivers_list else ["اكتب يدوياً"])
            truck_number = st.text_input("رقم لوحة الشاحنة")
            unit_type = st.selectbox("وحدة قياس الوزن حمولة", ["طن", "وحدة/عدد", "متر مكعب"])
            quantity = st.number_input("الكمية المشحونة المفرغة", min_value=0.0, value=25.0)
            
            payment_status = st.selectbox("حالة دفع حساب الفاتورة الحالية:", ["فاتورة غير مدفوعة.", "فاتورة مدفوعة مسبقاً."])
            
            st.markdown("<h3 style='color:#2563EB; font-size:13pt; margin-top:15px;'>🔒 الحسابات والأسعار المالية للرحلة (سرية للإدارة فقط)</h3>", unsafe_allow_html=True)
            row3_col1, row3_col2, row3_col3 = st.columns(3)
            with row3_col1: purchase_price = st.number_input("سعر الشراء من المصنع", min_value=0.0, value=185.0)
            with row3_col2: selling_price = st.number_input("سعر البيع النهائي للزبون", min_value=0.0, value=248.0)
            with row3_col3: transport_cost = st.number_input("تكلفة النقل والتوصيل المخصصة للسائق", min_value=0.0, value=1300.0)
            
            if st.button("🚀 ترحيل الشحنة واعتماد الفاتورة"):
                if customer_name and material_type and driver_name:
                    merged_material = f"{material_type} [{payment_status}]"
                    data = {
                        "customer_name": customer_name, 
                        "material_type": merged_material, 
                        "driver_name": driver_name, 
                        "truck_number": truck_number, 
                        "quantity": quantity, 
                        "unit_type": unit_type, 
                        "purchase_price_per_unit": purchase_price, 
                        "selling_price_per_unit": selling_price, 
                        "transport_cost": transport_cost, 
                        "trip_status": "في انتظار الشحن."
                    }
                    try:
                        supabase.table("shipments").insert(data).execute()
                        st.success("✔️ تم ترحيل الشحنة بنجاح!")
                    except Exception as ex: st.error(f"عطل في الاتصال: {ex}")

        elif page == "👥 كشف حسابات الزبائن":
            st.title("👥 كشف حسابات وإحصائيات الزبائن")
            st.write("---")
            if all_data:
                customers_set = sorted(list(set([r.get('customer_name', '').strip() for r in all_data if r.get('customer_name')])))
                
                st.markdown("### ⚙️ تسجيل تحصيل مالي (تعديل الديون للزبائن):")
                col_c, col_am = st.columns(2)
                with col_c: selected_cust_debt = st.selectbox("اختر اسم الزبون لتسجيل تسوية ماليّة له:", customers_set)
                with col_am: debt_to_pay = st.number_input("أدخل المبلغ المراد تسديده من طرف الزبون (د.ج):", min_value=0.0, step=500.0)
                
                if st.button("✅ تأكيد سداد المبلغ وتحديث حساب الزبون"):
                    cust_unpaid_trips = [r for r in all_data if r.get('customer_name', '').strip() == selected_cust_debt and r.get('payment_status') == "فاتورة غير مدفوعة."]
                    if cust_unpaid_trips and debt_to_pay > 0:
                        remaining_payment = debt_to_pay
                        for trip in cust_unpaid_trips:
                            trip_total = float(trip.get('total_invoice_amount', trip["total_sales"]))
                            if remaining_payment >= trip_total:
                                clean_mat = trip['clean_material']
                                new_merged = f"{clean_mat} [فاتورة مدفوعة مسبقاً.]"
                                supabase.table("shipments").update({"material_type": new_merged}).eq("id", trip['id']).execute()
                                remaining_payment -= trip_total
                        st.success(f"✔️ تم تحديث حساب الزبون وتسوية الديون بنجاح.")
                        st.rerun()
                    else: st.info("💡 لا توجد فواتير غير مدفوعة لهذا الزبون.")

                st.write("---")
                table_cust_html = """<table style="width:100%; border-collapse:collapse; direction:rtl; font-family:sans-serif; border:2px solid #1E3A8A;">
                <tr style="background-color:#1E3A8A; color:white;"><th style="padding:14px; text-align:right; font-size:13pt;">اسم الزبون / المؤسسة المستلمة</th><th style="padding:14px; text-align:center; font-size:13pt;">مجموع الشحنات المستلمة</th><th style="padding:14px; text-align:left; font-size:13pt;">المبالغ المستحقة (غير مدفوعة)</th><th style="padding:14px; text-align:left; font-size:13pt;">المبالغ المسددة (مدفوعة مسبقاً)</th></tr>"""
                for cust in customers_set:
                    cust_trips = [r for r in all_data if r.get('customer_name', '').strip() == cust]
                    total_trips_count = len(cust_trips)
                    unpaid_sum = sum(float(r.get('total_invoice_amount', r["total_sales"])) for r in cust_trips if r.get('payment_status') == "فاتورة غير مدفوعة.")
                    paid_sum = sum(float(r.get('total_invoice_amount', r["total_sales"])) for r in cust_trips if r.get('payment_status') == "فاتورة مدفوعة مسبقاً.")
                    table_cust_html += f"""<tr style="border-bottom:1px solid #E2E8F0;">
                    <td style="padding:14px; font-weight:bold; font-size:12pt; background-color:#fff; color:#0F172A;">{cust}</td>
                    <td style="padding:14px; text-align:center; font-weight:bold; font-size:12pt; background-color:#fff; color:#1E3A8A;">{total_trips_count} شحنة</td>
                    <td style="padding:14px; text-align:left; font-weight:bold; font-size:12pt; background-color:#fff; color:#DC2626;">{unpaid_sum:,.2f} د.ج</td>
                    <td style="padding:14px; text-align:left; font-weight:bold; font-size:12pt; background-color:#fff; color:#16A34A;">{paid_sum:,.2f} د.ج</td>
                    </tr>"""
                table_cust_html += "</table>"
                st.markdown(table_cust_html, unsafe_allow_html=True)
            else: st.info("💡 لا توجد بيانات شحنات بالسيرفر حالياً.")

        elif page == "➕ إضافة سائق جديد يدوياً":
            st.title("➕ إضافة واعتماد سائق جديد يدوياً")
            manual_dr_name = st.text_input("اسم السائق ثلاثي:")
            manual_dr_phone = st.text_input("رقم هاتف السائق:")
            manual_dr_truck = st.text_input("رقم الشاحنة / اللوحة:")
            if st.button("💾 حفظ وإدراج السائق"):
                if manual_dr_name and manual_dr_truck:
                    db_manual_data = {"driver_name": manual_dr_name, "phone_number": manual_dr_phone, "truck_number": manual_dr_truck, "license_image_url": "#", "gray_card_url": "#"}
                    supabase.table("drivers_registry").insert(db_manual_data).execute()
                    st.success("✔️ تم حفظ واعتماد السائق بنجاح.")

        elif page == "📋 سجل السائقين المعتمدين":
            st.title("📋 سجل ومستندات الوثائق الرسمية للسائقين")
            st.write("---")
            if registered_drivers:
                for idx, dr in enumerate(registered_drivers):
                    with st.expander(f"👤 السائق: {dr.get('driver_name')} — شاحنة رقم: {dr.get('truck_number')}"):
                        col_info, col_links = st.columns([1, 1])
                        with col_info:
                            st.write(f"**رقم الهاتف:** {dr.get('phone_number')}")
                            st.write(f"**تاريخ تقديم الطلب:** {dr.get('created_at', '')[:10]}")
                        with col_links:
                            lic_url = dr.get('license_image_url', '#')
                            gray_url = dr.get('gray_card_url', '#')
                            if lic_url and lic_url != "#":
                                st.markdown("**📄 رخصة السياقة المعاينة:**", unsafe_allow_html=True)
                                if "data:image" in lic_url: st.image(lic_url, width=300)
                                else: st.markdown(f"[فتح المستند]({lic_url})")
                                st.markdown("**🪪 البطاقة الرمادية للشاحنة:**", unsafe_allow_html=True)
                                if "data:image" in gray_url: st.image(gray_url, width=300)
                                else: st.markdown(f"[فتح المستند]({gray_url})")
                            else: st.info("ℹ️ تم تسجيل هذا السائق يدوياً.")
            else: st.info("💡 لا يوجد أي سائقين مسجلين حالياً.")

        elif page == "🚚 إدارة وحالة السائقين":
            st.title("🚚 لوحة تتبع حالات وإدارة سائقي الشاحنات")
            if drivers_list:
                selected_driver = st.selectbox("اختر اسم السائق المراد تتبع حالته:", drivers_list)
                driver_new_state = st.selectbox("حدد الوضعية اللوجستية الحالية للسائق:", ["متوفر", "غير متوفر", "في الطابور", "في الطريق", "في طريق العودة"])
                if st.button("💾 حفظ وتثبيت حالة السائق"):
                    st.session_state['drivers_status_db'][selected_driver] = driver_new_state
                    st.success("✔️ تم الحفظ بنجاح.")
                    st.rerun()

        elif page == "⚙️ تعديل حالة الشحنة":
            st.title("⚙️ إدارة وتحديث وضعية حركة الشحنة")
            if shipments_data:
                update_options = [f"الزبون: {r['customer_name']} [{str(r['id'])[:6]}]" for r in shipments_data]
                selected_to_update = st.selectbox("اختر الشحنة لتعديل وضعيتها:", update_options)
                new_status = st.selectbox("اختر الوضعية الجديدة:", ["في انتظار الشحن.", "في الطريق.", "تم التسليم.", "ألغيت."])
                if st.button("💾 حفظ وتحديث الحالة"):
                    up_id_short = selected_to_update.split("[")[-1].replace("]", "")
                    target_up_id = next((r['id'] for r in shipments_data if str(r['id'])[:6] == up_id_short), None)
                    if target_up_id:
                        supabase.table("shipments").update({"trip_status": new_status}).eq("id", target_up_id).execute()
                        st.success("✔️ تم التحديث.")
                        st.rerun()

        elif page == "🧾 استخراج الفواتير الرسمية":
            st.title("🧾 طباعة الفواتير الرسمية للزبائن")
            st.write("---")
            if all_data:
                invoice_options = [f"عميل: {r['customer_name']} - بيان: {r['clean_material']} [{str(r['id'])[:6]}]" for r in all_data]
                selected_invoice = st.selectbox("اختر رحلة معينة لتوليد وفحص فاتورتها المخصصة للزبون:", invoice_options)
                selected_id_short = selected_invoice.split("[")[-1].replace("]", "")
                target_row = next((r for r in all_data if str(r['id'])[:6] == selected_id_short), None)
                
                if target_row:
                    qty = float(target_row.get('quantity', 0))
                    sell_p = float(target_row.get('selling_price_per_unit', 0))
                    total_inv = float(target_row.get('total_invoice_amount', qty * sell_p))
                    t_date = target_row.get('trip_date', target_row.get('created_at', '')[:10])
                    
                    invoice_html = f"""
                    <div style="text-align: left; margin-bottom: 10px;">
                        <button onclick="window.print()" style="padding: 10px 20px; background-color: #1E3A8A; color: white; border: none; font-size: 13pt; font-weight: bold; cursor: pointer; border-radius: 4px;">اضغط هنا لحفظ الفاتورة كـ PDF أو طباعتها فوراً</button>
                    </div>
                    <div id="print-area" style="border: 3px double #000000; padding: 30px; background-color: #ffffff; color: #000000; font-family: 'Traditional Arabic', 'Times New Roman', serif; direction: rtl; text-align: right;">
                        <div style="text-align: center; border-bottom: 2px solid #000000; padding-bottom: 10px; margin-bottom: 20px;">
                            <h1 style="font-size: 28pt; color: #000000; margin: 0;">شركة بشائر الجنوب</h1>
                            <p style="font-size: 14pt; margin: 5px 0 0 0;">للخدمات اللوجستية ونقل البضائع</p>
                        </div>
                        <h2 style="text-align: center; font-size: 20pt; color: #000000; text-decoration: underline; margin-bottom: 25px; border: none;">مستند فاتورة شحنة رسمية</h2>
                        <table style="width: 100%; font-size: 14pt; margin-bottom: 25px; border-collapse: collapse;">
                            <tr><td style="padding: 6px; font-weight: bold; width: 25%;">تاريخ وتوقيت الشحنة:</td><td style="padding: 6px; border-bottom: 1px dotted #000000; font-weight: bold; color: #000;">{t_date}</td></tr>
                            <tr><td style="padding: 6px; font-weight: bold;">اسم الزبون المستلم:</td><td style="padding: 6px; border-bottom: 1px dotted #000000;">{target_row['customer_name']}</td></tr>
                            <tr><td style="padding: 6px; font-weight: bold;">السائق المكلف:</td><td style="padding: 6px; border-bottom: 1px dotted #000000;">{target_row['driver_name']}</td></tr>
                            <tr><td style="padding: 6px; font-weight: bold;">رقم لوحة الشاحنة:</td><td style="padding: 6px; border-bottom: 1px dotted #000000;">{target_row['truck_number']}</td></tr>
                            <tr><td style="padding: 6px; font-weight: bold;">حالة وضعية الحركة:</td><td style="padding: 6px; border-bottom: 1px dotted #000000;">{target_row.get('trip_status', '')}</td></tr>
                            <tr><td style="padding: 6px; font-weight: bold;">الوضعية المادية للحساب:</td><td style="padding: 6px; border-bottom: 1px dotted #000000; font-weight: bold;">{target_row['payment_status']}</td></tr>
                        </table>
                        <table style="width: 100%; border-collapse: collapse; margin-top: 20px; font-size: 13pt;">
                            <thead>
                                <tr style="background-color: #f2f2f2;">
                                    <th style="border: 1px solid #000000; padding: 10px; text-align: center;">بيان مادة البضاعة</th>
                                    <th style="border: 1px solid #000000; padding: 10px; text-align: center;">الوحدة</th>
                                    <th style="border: 1px solid #000000; padding: 10px; text-align: center;">الكمية</th>
                                    <th style="border: 1px solid #000000; padding: 10px; text-align: center;">سعر البيع</th>
                                    <th style="border: 1px solid #000000; padding: 10px; text-align: center;">الحساب الإجمالي</th>
                                </tr>
                            </thead>
                            <tbody>
                                <tr>
                                    <td style="border: 1px solid #000000; padding: 10px; text-align: center;">{target_row['clean_material']}</td>
                                    <td style="border: 1px solid #000000; padding: 10px; text-align: center;">{target_row.get('unit_type', 'طن')}</td>
                                    <td style="border: 1px solid #000000; padding: 10px; text-align: center;">{qty}</td>
                                    <td style="border: 1px solid #000000; padding: 10px; text-align: center;">{sell_p:,.2f} د.ج</td>
                                    <td style="border: 1px solid #000000; padding: 10px; text-align: center;">{total_inv:,.2f} د.ج</td>
                                </tr>
                                <tr style="background-color: #f2f2f2; font-weight: bold; font-size: 15pt;">
                                    <td colspan="4" style="border: 1px solid #000000; padding: 10px; text-align: left;">الصافي الإجمالي المالي للفاتورة:</td>
                                    <td style="border: 1px solid #000000; padding: 10px; text-align: center;">{total_inv:,.2f} د.ج</td>
                                </tr>
                            </tbody>
                        </table>
                        <table style="width: 100%; margin-top: 60px; font-size: 14pt; font-weight: bold;">
                            <tr><td style="text-align: right; width: 100%; padding-right: 20px;">إقرار بالاستلام وتوقيع الزبون المعتمد:<br><br><br>_______________________________________________________</td></tr>
                        </table>
                    </div>
                    """
                    st.components.v1.html(invoice_html, height=580, scrolling=True)
            else: st.info("💡 لا توجد شحنات في السيرفر حالياً.")

        elif page == "🗄️ أرشيف الشحنات المكتملة":
            st.title("🗄️ الأرشيف المركزي للشحنات المكتملة والمسلّمة")
            if archived_data:
                table_arc_html = """<table style="width:100%; border-collapse:collapse; direction:rtl; font-family:sans-serif; border:1px solid #CBD5E1;">
                <tr style="background-color:#0F172A; color:white;"><th style="padding:12px; text-align:right;">تاريخ التوصيل والاعتماد</th><th style="padding:12px;">الزبون المستلم</th><th style="padding:12px;">المادة</th><th style="padding:12px;">السائق</th><th style="padding:12px; text-align:center;">الكمية</th><th style="padding:12px; text-align:left;">إجمالي الفاتورة</th></tr>"""
                for r in archived_data:
                    t_date = r.get('trip_date', r.get('created_at', '')[:10])
                    table_arc_html += f"<tr><td style='padding:12px; color:#475569;'>{t_date}</td><td style='padding:12px; font-weight:bold;'>{r.get('customer_name','')}</td><td style='padding:12px;'>{r['clean_material']}</td><td style='padding:12px;'>{r.get('driver_name','')}</td><td style='padding:12px; text-align:center;'>{float(r.get('quantity',0)):,.2f}</td><td style='padding:12px; text-align:left; font-weight:bold;'>{float(r.get('total_invoice_amount',r['total_sales'])):,.2f} د.ج</td></tr>"
                table_arc_html += "</table>"
                st.markdown(table_arc_html, unsafe_allow_html=True)
            else: st.info("💡 الأرشيف فارغ حالياً.")

        elif page == "🗑️ حذف الشحنات":
            st.title("🗑️ حذف القيود والشحنات")
            if all_data:
                delete_options = [f"الزبون: {r['customer_name']} [{str(r['id'])[:6]}]" for r in all_data]
                selected_to_delete = st.selectbox("حدد الشحنة للمسح النهائي:", delete_options)
                if st.button("⚠️ تأكيد مسح الشحنة نهائياً"):
                    del_id_short = selected_to_delete.split("[")[-1].replace("]", "")
                    target_del_id = next((r['id'] for r in all_data if str(r['id'])[:6] == del_id_short), None)
                    if target_del_id:
                        supabase.table("shipments").delete().eq("id", target_del_id).execute()
                        st.success("🗑️ تم الحذف بنجاح.")
                        st.rerun()
    else: st.warning("🔒 الرمز السري للإدارة غير صحيح.")