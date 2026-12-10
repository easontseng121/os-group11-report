"""Reproduce Week 3 from a sanitized hourly aggregation or the official CSV."""
import argparse, json, math, urllib.request
from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[1]
URL='https://raw.githubusercontent.com/logpai/loghub/master/Linux/Linux_2k.log_structured.csv'
AUTH={'E16','E17','E18'}
KEY=['hour','component','event_id']
def aggregate(raw):
    d=pd.read_csv(raw,keep_default_na=False)
    d=d.loc[d.LineId.between(1,149)].copy()
    assert list(d.LineId)==list(range(1,150)), 'Expected source LineId 1–149 in order'
    d['hour']=pd.to_datetime('2000 '+d.Month+' '+d.Date.astype(str)+' '+d.Time,format='%Y %b %d %H:%M:%S').dt.strftime('%m-%d %H:00')
    d['component']=d.Component.str.replace(r'\(.*\)$','',regex=True)
    d['event_id']=d.EventId
    assert set(d.loc[d.EventTemplate.str.contains('authentication failure',case=False),'event_id'])==AUTH
    return d.groupby(KEY).size().rename('count').reset_index().sort_values(KEY).reset_index(drop=True)
def main():
    p=argparse.ArgumentParser(); p.add_argument('--input',type=Path); p.add_argument('--download',action='store_true'); a=p.parse_args()
    data=pd.read_csv(ROOT/'data/hourly_counts.csv').sort_values(KEY).reset_index(drop=True)
    if a.download:
        a.input=ROOT/'Linux_2k.log_structured.csv'; urllib.request.urlretrieve(URL,a.input)
    if a.input:
        actual=aggregate(a.input); pd.testing.assert_frame_equal(actual,data); print('Official CSV aggregation matches bundled counts.')
    assert data['count'].sum()==149
    assert not data.duplicated(KEY).any()
    data['auth']=data['count'].where(data.event_id.isin(AUTH),0)
    svc=data.groupby('component')['count'].sum().sort_values(ascending=False)
    events=data.groupby('event_id')['count'].sum().sort_values(ascending=False)
    hourly=data.groupby('hour')[['count','auth']].sum().sort_index(); hourly['flagged']=hourly.auth>=10
    sensitivity=pd.Series({n:int((hourly.auth>=n).sum()) for n in [5,8,10,12,15]})
    out=ROOT/'docs/figures'; out.mkdir(exist_ok=True)
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False,'axes.titleweight':'bold','axes.grid':True,'axes.axisbelow':True,'grid.alpha':.18})
    def save(name,title,ylabel,draw):
        fig,ax=plt.subplots(figsize=(9,4.3)); draw(ax); ax.set(title=title,ylabel=ylabel); ax.grid(axis='x',visible=False); fig.tight_layout(); fig.savefig(out/name,dpi=150,bbox_inches='tight'); plt.close(fig)
    def bars(ax,s):
        bars=ax.bar([str(x) for x in s.index],s.values,color='#327b83'); ax.bar_label(bars,padding=3); ax.set_ylim(0,max(s.values)*1.2); ax.tick_params(axis='x',labelrotation=25)
    save('01_components.png','Recorded events by Linux component','Log records',lambda ax:bars(ax,svc))
    save('02_templates.png','Frequency of event templates','Log records',lambda ax:bars(ax,events))
    times=pd.to_datetime('2000-'+hourly.index,format='%Y-%m-%d %H:%M')
    import matplotlib.dates as mdates
    def timeline(ax,col):
        ax.scatter(times,hourly[col],color='#327b83',s=43,zorder=3); ax.vlines(times,0,hourly[col],color='#8bb4b9',alpha=.7); ax.xaxis.set_major_locator(mdates.DayLocator()); ax.xaxis.set_major_formatter(mdates.DateFormatter('%b %d')); ax.set_xlabel('Recorded date (June; year not used)'); ax.set_ylim(bottom=-.5)
    save('03_activity.png','Log volume by observed hour','Records / hour',lambda ax:timeline(ax,'count'))
    def anomaly(ax):
        timeline(ax,'auth'); ax.axhline(10,color='#c27632',linestyle='--',label='Flag threshold ≥ 10'); f=hourly.flagged; ax.scatter(times[f],hourly.auth[f],color='#b44936',s=70,zorder=4,label='Flagged hours'); ax.legend(loc='upper right')
    save('04_anomalies.png','Authentication-failure messages by hour','Messages / hour',anomaly)
    save('05_sensitivity.png','Flagged hours under different thresholds','Flagged hours',lambda ax:bars(ax,sensitivity))
    hourly.to_csv(out/'hourly_results.csv'); svc.to_csv(out/'component_counts.csv',header=['count']); events.to_csv(out/'template_counts.csv',header=['count']); sensitivity.to_csv(out/'threshold_results.csv',header=['flagged_hours'])
    s={'records':int(data['count'].sum()),'components':svc.to_dict(),'templates':events.to_dict(),'observed_hours':len(hourly),'auth_failures':int(hourly.auth.sum()),'peak_hour':hourly['count'].idxmax(),'peak_records':int(hourly['count'].max()),'flagged_hours':hourly.index[hourly.flagged].tolist(),'sensitivity':sensitivity.to_dict(),'rare_templates':events[events<=2].to_dict()}
    (out/'summary.json').write_text(json.dumps(s,indent=2)); print(json.dumps(s,indent=2))
if __name__=='__main__':main()
