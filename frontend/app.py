from custom_alerts import personalized_alerts_panel
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
import requests
from pathlib import Path
from html import escape
from plotly.subplots import make_subplots
from streamlit_option_menu import option_menu
from api_client import api_get, api_post, api_patch, check_api

st.set_page_config(page_title='DeFi Insight AI', page_icon='📊', layout='wide', initial_sidebar_state='expanded')
css = Path(__file__).parent / 'style.css'
if css.exists():
    st.markdown(f'<style>{css.read_text(encoding="utf-8")}</style>', unsafe_allow_html=True)

TOKENS = ['ETH', 'UNI', 'AAVE', 'LINK', 'CRV', 'COMP']
CHAINS = ['ethereum', 'arbitrum', 'optimism', 'base']
NAMES = dict(zip(TOKENS, ['Ethereum', 'Uniswap', 'Aave', 'Chainlink', 'Curve Finance', 'Compound']))
COLORS = ['#43E7B0', '#818CF8', '#F59E0B', '#EC4899', '#38BDF8', '#A78BFA']
METRICS = {'txcount':'Transaction Count', 'daa':'Daily Active Addresses', 'fees_paid_usd':'Transaction Fees (USD)', 'tvl':'Total Value Locked', 'stables_mcap':'Stablecoin Market Cap', 'aa_last7d':'Active Addresses - 7 Days', 'app_fees_usd':'Application Fees', 'gas_per_second':'Gas per Second', 'txcosts_median_usd':'Median Transaction Cost'}

def esc(value):
    return escape(str(value))

def money(value):
    return 'N/A' if pd.isna(value) else f'${value:,.2f}'

def html(content):
    # Remove Markdown indentation so HTML is never displayed as a code block.
    st.markdown(''.join(line.strip() for line in content.splitlines()), unsafe_allow_html=True)

def frame(endpoint, params=None):
    df = pd.DataFrame(api_get(endpoint, params))
    if 'date' in df:
        df['date'] = pd.to_datetime(df['date'], utc=True)
    return df

def section(title, subtitle):
    html(f'<div class="page-header"><div class="page-eyebrow">DEFI INSIGHT / ANALYTICS TERMINAL</div><div class="page-title">{esc(title)}</div><div class="page-subtitle">{esc(subtitle)}</div></div>')

def kpi(label, value, detail='', color='#F1F5F9'):
    html(f'<div class="kpi-card"><div class="kpi-label">{esc(label)}</div><div class="kpi-value" style="color:{color}">{esc(value)}</div><div class="kpi-detail">{esc(detail)}</div></div>')

def cards(items):
    for col, item in zip(st.columns(len(items)), items):
        with col:
            kpi(*item)

def chart(fig, height=430):
    fig.update_layout(template='plotly_dark', paper_bgcolor='#080B12', plot_bgcolor='#080B12', font=dict(family='Arial', color='#94A3B8', size=11), title_font=dict(size=15,color='#E8EDF5'), height=height, margin=dict(l=20,r=20,t=65,b=25), hovermode='x unified', legend=dict(orientation='h',y=1.03,x=1,xanchor='right'), colorway=COLORS)
    fig.update_xaxes(gridcolor='#1B2533', zeroline=False)
    fig.update_yaxes(gridcolor='#1B2533', zeroline=False)
    st.plotly_chart(fig, use_container_width=True)

def table(df):
    st.dataframe(df, hide_index=True, use_container_width=True)

def download(df, filename):
    st.download_button('Download CSV', df.to_csv(index=False), file_name=filename, mime='text/csv')

def disclaimer():
    st.caption('Academic research prototype. Forecasts, signals and risk scores are experimental and are not financial advice.')

def candles(df):
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, row_heights=[.75,.25], vertical_spacing=.05)
    fig.add_trace(go.Candlestick(x=df.date, open=df.open, high=df.high, low=df.low, close=df.close, increasing_line_color='#43E7B0', decreasing_line_color='#F87185', name='WETH/USDC'), row=1,col=1)
    fig.add_trace(go.Bar(x=df.date,y=df.volume,marker_color=['#43E7B0' if c>=o else '#F87185' for o,c in zip(df.open,df.close)],name='Volume'),row=2,col=1)
    fig.update_layout(title='WETH/USDC | Uniswap V3',xaxis_rangeslider_visible=False,showlegend=False)
    fig.update_yaxes(title_text='Price (USD)',row=1,col=1)
    fig.update_yaxes(title_text='Volume (USD)',row=2,col=1)
    fig.add_hline(y=float(df.iloc[-1].close),line_dash='dot',line_color='#43E7B0',annotation_text=money(df.iloc[-1].close),row=1,col=1)
    return fig

def comparison(tokens, days):
    frames=[]
    for token in tokens:
        df=frame('/market/history',{'symbol':token,'days':days})
        if not df.empty:
            df['day']=df.date.dt.normalize()
            frames.append(df.sort_values('date').drop_duplicates('day',keep='last'))
    if frames:
        wide=pd.concat(frames).pivot_table(index='day',columns='symbol',values='price_usd').dropna()
        if not wide.empty and (wide.iloc[0]>0).all():
            fig=px.line(wide/wide.iloc[0]*100,title='Relative asset performance | Base 100',color_discrete_sequence=COLORS)
            fig.add_hline(y=100,line_dash='dot',line_color='#64748B')
            chart(fig)
        else:
            st.info('No common valid dates for selected assets.')

def overview_page():
    section('Market pulse','Decentralized markets. Intelligent insights.')
    p=api_get('/prediction/latest'); a=api_get('/anomalies/metrics'); m=api_get('/prediction/metrics'); market=frame('/market')
    change=p['predicted_change_percent']
    cards([('WETH / USDC',money(p['current_close']),f"Last close: {p['last_observation']}"),('AI Forecast - J+1',money(p['predicted_close']),f'{change:+.2f}% | Experimental RF','#43E7B0' if change>=0 else '#F87185'),('Market Risk Index',p['risk_level'],f"{p['daily_volatility_7d_percent']:.2f}% daily volatility",{'Low':'#43E7B0','Moderate':'#FBBF24','High':'#F87185'}.get(p['risk_level'],'#F1F5F9')),('Anomaly Monitor',a['total_anomalies'],f"{a['total_observations']} sessions analyzed")])
    html(f'<div class="forecast-strip"><strong>REFERENCE FORECAST</strong> &nbsp; / &nbsp; {money(p["reference_forecast"])} &nbsp; / &nbsp; {esc(p["selected_method"].replace("_"," ").title())} &nbsp; / &nbsp; Target: {esc(p["prediction_date"])}</div>')
    left,right=st.columns([2.5,1])
    with left:
        period=st.selectbox('Chart period',[30,60,90,180],index=2,format_func=lambda x:f'{x} days')
        pool=frame('/pool/ohlcv',{'days':period})
        if not pool.empty: chart(candles(pool),490)
    with right:
        parts=['<div class="terminal-panel"><div class="panel-heading">Asset watchlist</div>']
        for _,r in market.iterrows():
            s=str(r['symbol']); color=COLORS[TOKENS.index(s)] if s in TOKENS else '#94A3B8'; icon='Ξ' if s=='ETH' else s[:1]
            parts.append(f'<div class="asset-row"><div class="asset-icon" style="color:{color}">{esc(icon)}</div><div class="asset-info"><div class="asset-symbol">{esc(s)}</div><div class="asset-name">{esc(NAMES.get(s,s))}</div></div><div class="asset-price">{esc(money(r["price_usd"]))}</div></div>')
        parts.append('</div>')
        html(''.join(parts))
        st.caption('CoinGecko | Latest saved market data')
    st.subheader('Model intelligence')
    cards([('Random Forest MAE',money(m['random_forest']['mae']),'Out-of-sample test error'),('Directional Accuracy',f"{m['random_forest']['direction_accuracy']:.1f}%",f"{m['test_size']} test observations"),('Baseline MAE',money(m['baseline']['mae']),'Persistence benchmark')])
    st.subheader('Market performance')
    comparison(st.multiselect('Tracked assets',TOKENS,default=TOKENS,key='overview_assets'),90)
    with st.expander('Market data terminal'): table(market)
    disclaimer()

def market_page():
    section('Market analysis','Historical prices, volumes and market capitalization')
    l,r=st.columns(2); token=l.selectbox('Select token',TOKENS); days=r.selectbox('Number of observations',[30,60,90,180,365],index=2)
    df=frame('/market/history',{'symbol':token,'days':days})
    if df.empty: st.warning('No market data available.'); return
    last=df.iloc[-1]; change=(last.price_usd/df.iloc[0].price_usd-1)*100
    cards([(f'{token} price',money(last.price_usd),f'{change:+.2f}% over selection'),('Market capitalization',money(last.market_cap)),('Trading volume',money(last.volume)),('Highest observed price',money(df.price_usd.max()))])
    st.caption(f'Latest saved observation: {last.date}')
    chart(px.area(df,x='date',y='price_usd',title=f'{token} | Historical price',color_discrete_sequence=COLORS))
    chart(px.bar(df,x='date',y='volume',title='Trading volume',color_discrete_sequence=COLORS),330)
    st.subheader('Asset comparison'); comparison(st.multiselect('Assets',TOKENS,default=TOKENS),days)
    with st.expander('Historical data'): table(df)
    download(df,f'{token}_market.csv')

def uniswap_page():
    section('Liquidity pool','WETH/USDC | Uniswap V3 | Ethereum mainnet')
    days=st.select_slider('Daily candles',[30,60,90,120,180],value=90)
    df=frame('/pool/ohlcv',{'days':days}); ind=frame('/pool/indicators',{'days':days})
    if df.empty or ind.empty: st.warning('Pool data unavailable.'); return
    last=df.iloc[-1]
    cards([('Closing price',money(last.close)),('Daily high',money(last.high)),('Daily low',money(last.low)),('Pool volume',money(last.volume))])
    st.caption(f'Last completed candle: {last.date}')
    chart(candles(df),600)
    chart(px.line(ind,x='date',y=['close','sma_7','sma_14','ema_26'],title='Moving averages',color_discrete_sequence=COLORS))
    l,r=st.columns(2)
    with l:
        fig=px.line(ind,x='date',y='rsi_14',title='Relative strength index'); fig.add_hline(y=70,line_dash='dash',line_color='#F87185'); fig.add_hline(y=30,line_dash='dash',line_color='#43E7B0'); fig.update_yaxes(range=[0,100]); chart(fig,350)
    with r:
        fig=go.Figure(); fig.add_scatter(x=ind.date,y=ind.macd,name='MACD'); fig.add_scatter(x=ind.date,y=ind.macd_signal,name='Signal'); fig.add_bar(x=ind.date,y=ind.macd-ind.macd_signal,name='Histogram'); fig.update_layout(title='MACD'); chart(fig,350)
    download(df,'uniswap_weth_usdc.csv')

def prediction_page():
    section('AI forecast','Random Forest regression | Daily prediction')
    p=api_get('/prediction/latest'); m=api_get('/prediction/metrics'); rf=m['random_forest']; b=m['baseline']
    cards([('Last close',money(p['current_close'])),('Random Forest forecast',money(p['predicted_close']),f"{p['predicted_change_percent']:+.2f}%"),('Reference forecast',money(p['reference_forecast']),p['selected_method'])])
    st.caption(f"Forecast date: {p['prediction_date']} | Last observation: {p['last_observation']}")
    if p['selected_method']=='naive_baseline': st.warning('The naive baseline achieved a lower validation MAE. Random Forest remains an experimental forecast.')
    else: st.info('Random Forest was selected using validation MAE.')
    st.subheader('Model evaluation')
    cards([('MAE',money(rf['mae'])),('RMSE',money(rf['rmse'])),('MAPE',f"{rf['mape']:.2f}%"),('Directional accuracy',f"{rf['direction_accuracy']:.2f}%")])
    table(pd.DataFrame({'Metric':list(rf),'Random Forest':list(rf.values()),'Naive baseline':[b[k] for k in rf]}).round(4))
    e=frame('/prediction/evaluation'); imp=frame('/prediction/importance')
    if not e.empty: chart(px.line(e,x='date',y=['actual_close','predicted_close','baseline_close'],title='Actual vs predicted | Test set',color_discrete_sequence=COLORS),500)
    l,r=st.columns(2)
    with l: chart(px.bar(x=['Random Forest','Naive baseline'],y=[rf['mae'],b['mae']],labels={'x':'Model','y':'MAE (USD)'},title='Error comparison'),350)
    with r:
        if not imp.empty: chart(px.bar(imp.sort_values('importance'),x='importance',y='feature',orientation='h',title='Feature importance'),350)
    st.subheader('Chronological data split'); cards([('Training',m['train_size']),('Validation',m['validation_size']),('Test',m['test_size'])])
    st.caption('The persistence baseline predicts zero change; directional accuracy is not directly comparable to a directional classifier.')
    with st.expander('Model configuration'): st.json(m['best_parameters']); st.write(m['features'])
    st.subheader('Prediction history'); table(frame('/prediction/history')); disclaimer()

def onchain_page():
    section('On-chain intelligence','Blockchain fundamentals | growthepie')
    l,r=st.columns(2); chain=l.selectbox('Network',CHAINS,format_func=str.title)
    available=[x['metric_key'] for x in api_get('/onchain/metrics',{'chain':chain})]
    if not available: st.warning('No metrics available.'); return
    metric=r.selectbox('Indicator',available,index=available.index('txcount') if 'txcount' in available else 0,format_func=lambda x:METRICS.get(x,x))
    df=frame('/onchain',{'chain':chain,'metric':metric})
    if df.empty: st.warning('No observations available.'); return
    cards([('Latest value',f'{df.iloc[-1].value:,.2f}'),('Average value',f'{df.value.mean():,.2f}'),('Observations',len(df))]); st.caption(f'Latest saved date: {df.date.max()}')
    chart(px.area(df,x='date',y='value',title=f'{chain.title()} | {METRICS.get(metric,metric)}'))
    selected=st.multiselect('Compare networks',CHAINS,default=CHAINS,format_func=str.title)
    frames=[frame('/onchain',{'chain':c,'metric':metric}) for c in selected]; frames=[f for f in frames if not f.empty]
    if frames: chart(px.line(pd.concat(frames),x='date',y='value',color='origin_key',title=METRICS.get(metric,metric),color_discrete_sequence=COLORS))
    st.caption('These metrics describe network-level activity, not the individual Uniswap pool.')
    with st.expander('On-chain dataset'): table(df)
    download(df,f'{chain}_{metric}.csv')

def risk_page():
    section('Risk engine','Isolation Forest | Technical risk indicators')
    r=api_get('/risk'); m=api_get('/anomalies/metrics'); df=frame('/anomalies')
    cards([('Risk level',r['risk_level']),('Risk score',r['risk_score']),('Daily volatility',f"{r['volatility']:.2f}%"),('Analytical signal',r['signal'])]); st.caption(f"Risk evaluated using observations on {r['date']}")
    if df.empty: st.warning('No anomaly results.'); return
    a=df[df.is_anomaly==1]; cards([('Analyzed days',m['total_observations']),('Detected anomalies',m['total_anomalies']),('Test anomaly rate',f"{m['test_anomaly_rate_percent']:.2f}%")])
    fig=go.Figure(); fig.add_scatter(x=df.date,y=df.close,name='Closing price',line=dict(color='#38BDF8')); fig.add_scatter(x=a.date,y=a.close,mode='markers',name='Anomalies',marker=dict(color='#F87185',size=10,symbol='diamond')); fig.update_layout(title='Isolation Forest | Detected anomalies'); chart(fig,500)
    df['classification']=df.is_anomaly.map({0:'Normal',1:'Anomaly'}); chart(px.scatter(df,x='return_1d',y='volume_change',color='classification',hover_data=['date','anomaly_score'],title='Return vs volume change',color_discrete_map={'Normal':'#43E7B0','Anomaly':'#F87185'}))
    fig=px.line(df,x='date',y='anomaly_score',title='Anomaly score evolution'); fig.add_hline(y=0,line_dash='dash',line_color='#F87185'); chart(fig,350)
    st.subheader('Detected anomaly details'); table(a.sort_values('anomaly_score',ascending=False)); download(a,'detected_anomalies.csv'); st.caption('Without labeled anomalies, detection rates cannot be interpreted as classification accuracy.'); disclaimer()

def alerts_page():
    section('Alerts & automation','Market monitoring | Data pipeline management')
    personalized_alerts_panel()
    st.divider()
    status=api_get('/refresh/status'); cards([('Pipeline status',status['status'].upper()),('Current step',status.get('current_step') or 'None')]); st.caption(f"Last completion: {status.get('finished_at') or 'Not recorded'}")
    if status.get('error'): st.error(status['error'])
    l,r=st.columns(2)
    if l.button('Refresh all data',type='primary',disabled=status['running']): api_post('/refresh'); st.rerun()
    if r.button('Check pipeline status'): st.cache_data.clear(); st.rerun()
    st.divider(); st.subheader('Notification history'); alerts=api_get('/alerts'); cards([('Notifications',len(alerts)),('Unread',sum(a['status']=='new' for a in alerts))])
    if not alerts: st.info('No alerts available.')
    for a in alerts:
        with st.container(border=True):
            st.text(a['alert_type']); st.text(a['message']); st.caption(f"{a['created_at']} | {a['status']}")
            if a['status']=='new' and st.button('Mark as read',key=f"alert_{a['id']}"): api_patch(f"/alerts/{a['id']}/read"); st.rerun()
    with st.form('test_alert'):
        message=st.text_input('Test alert message','DeFi Insight AI - Monitoring test.'); submitted=st.form_submit_button('Create test alert')
        if submitted:
            if message.strip(): api_post('/alerts',{'alert_type':'MANUAL_TEST','message':message}); st.rerun()
            else: st.warning('Enter an alert message.')
    st.caption('n8n workflows use the same FastAPI alert and refresh endpoints.')


PAGES={'Overview':overview_page,'Market Analysis':market_page,'Uniswap Pool':uniswap_page,'AI Prediction':prediction_page,'On-chain Analytics':onchain_page,'Risk & Anomalies':risk_page,'Alerts & Automation':alerts_page}
with st.sidebar:
    html('<div class="brand"><div class="brand-icon"><svg width="25" height="25" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M2 12h5l3-8 4 16 3-8h5"/></svg></div><div><div class="brand-name">defi insight.</div><div class="brand-subtitle">INTELLIGENCE TERMINAL</div></div></div>')
    st.caption('WORKSPACE')
    page=option_menu(None,list(PAGES),icons=['grid-1x2','graph-up-arrow','currency-exchange','cpu','diagram-3','shield-exclamation','bell'],default_index=0,styles={'container':{'padding':'0!important','background-color':'transparent'},'icon':{'color':'#8290A5','font-size':'16px'},'nav-link':{'font-size':'13px','text-align':'left','margin':'5px 0','padding':'12px 14px','border-radius':'8px','color':'#AAB6C8','--hover-color':'#17212F'},'nav-link-selected':{'background-color':'#16372F','color':'#43E7B0','font-weight':'600'}})
    st.divider(); st.caption('SYSTEM HEALTH'); health=check_api()
    for label,active in [('API Gateway',health.get('status')!='offline'),('PostgreSQL',health.get('database')=='connected'),('Prediction Engine',health.get('prediction_model',False)),('Anomaly Engine',health.get('anomaly_model',False))]:
        cls='status-dot' if active else 'status-dot offline'; html(f'<div class="status-row"><div class="{cls}"></div>{esc(label)}</div>')
    st.divider(); st.caption('DATA SOURCES'); html('<div class="status-row">CoinGecko / Market</div><div class="status-row">Uniswap V3 / Pools</div><div class="status-row">growthepie / On-chain</div>'); st.caption('Data served from local storage.')
    if st.button('Reload workspace',use_container_width=True): st.cache_data.clear(); st.rerun()
    st.caption('DEFI INSIGHT AI / V1.0'); st.caption('Academic Research Edition')
if health.get('status')=='offline':
    st.error('FastAPI is not running. Start the backend on port 8000.'); st.code('python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000'); st.stop()
try:
    PAGES[page]()
except requests.RequestException as error:
    st.error(f'API communication error: {error}')
except Exception as error:
    st.error(f'Application error: {error}'); st.exception(error)
html('<div class="terminal-footer"><span>DEFI INSIGHT AI © 2026</span><span>ACADEMIC RESEARCH EDITION</span></div>')
