"""Descriptive, non-decisional QA/liquidity/dependence for expanded DEV."""
from collections import Counter
from decimal import Decimal as D
from itertools import combinations,product
from math import fsum,log,sqrt
from d1_metrics import type7_quantile
from expanded_scope import ASSETS,ORIGINAL,NEW,BLOCKS,CELLS,scope,TF_US
from expanded_source import HOUR,DAY,dec

GROUPS={'BTCUSDT':'POW_PAYMENTS','LTCUSDT':'POW_PAYMENTS','BCHUSDT':'POW_PAYMENTS',
        'ETHUSDT':'PLATFORMS','SOLUSDT':'PLATFORMS','BNBUSDT':'PLATFORMS','ADAUSDT':'PLATFORMS','DOTUSDT':'PLATFORMS',
        'XRPUSDT':'PAYMENTS','LINKUSDT':'INFRA_DEFI_MEDIA','UNIUSDT':'INFRA_DEFI_MEDIA','THETAUSDT':'INFRA_DEFI_MEDIA'}

def quartiles(xs):
    xs=list(xs)
    return {k:type7_quantile(xs,D(p)) if xs else None for k,p in [('q1','.25'),('median','.5'),('q3','.75')]}

def longest(flags):
    best=run=0
    for f in flags:
        run=run+1 if f else 0;best=max(best,run)
    return best

def coverage_liquidity(cell):
    p=cell['manifest']['plan'];start,end,prefix=p['start_us'],p['end_us'],p['prefix_start_us']
    native={x['open_time_us']:x for x in cell['native']}
    expected=list(range(start,end,HOUR));obs=[native[t] for t in expected if t in native]
    volume=[dec(x['quote_volume']) for x in obs];trades=[x['trade_count'] for x in obs]
    daily=[]
    for row in cell['derived']['1d']['audit']:
        t=row['open_time_us']
        if t>=start:
            daily.append(dict(open_time_us=t,complete=row['complete'],observed_hours=row['observed_native_bars'],
                              quote_volume_usdt=row['quote_volume'] if row['complete'] else None,
                              trade_count=row['trade_count'] if row['complete'] else None))
    out={'asset':p['asset'],'block':p['segment'],'expected_native':len(expected),'observed_native':len(obs),
         'prefix_expected':(start-prefix)//HOUR,'prefix_observed':sum(t<start for t in native),
         'missing_native':len(expected)-len(obs),'coverage':D(len(obs))/len(expected),
         'zero_volume_n':sum(dec(x['volume'])==0 for x in obs),
         'zero_quote_volume_n':sum(x==0 for x in volume),'zero_trades_n':sum(x==0 for x in trades),
         'largest_missing_run_hours':longest(t not in native for t in expected),
         'largest_zero_volume_run_hours':longest(t in native and dec(native[t]['volume'])==0 for t in expected),
         'largest_zero_trade_run_hours':longest(t in native and native[t]['trade_count']==0 for t in expected),
         'hourly_quote_volume_usdt':quartiles(volume),'hourly_trade_count':quartiles(trades),
         'daily_quote_volume_usdt':quartiles(dec(x['quote_volume_usdt']) for x in daily if x['complete']),
         'daily_trade_count':quartiles(x['trade_count'] for x in daily if x['complete']),'daily':daily,
         'missing_archives':'NONE_IN_ADMITTED_FIXTURE; MISSING_ARCHIVE_BLOCKS_PREPARATION'}
    for n in ('zero_volume','zero_quote_volume','zero_trades'):
        out[n+'_fraction']=D(out[n+'_n'])/len(obs) if obs else None
    by_tf={}
    for tf,step in TF_US.items():
        rows=cell['derived'][tf]['analytical'];islands={}
        for x in rows:
            v=islands.setdefault(x['analysis_island_id'],dict(prefix_bars=0,scored_bars=0))
            v['prefix_bars' if x['open_time_us']<start else 'scored_bars']+=1
        n=sum(x['scored_bars'] for x in islands.values())
        by_tf[tf]=dict(expected=(end-start)//step,score_kept=n,missing=(end-start)//step-n,
                       islands=islands,minimum_bars=90 if tf=='1d' else 540,
                       density_support='VALID' if n >= (90 if tf=='1d' else 540) else 'INCONCLUSIVE')
    return out|{'timeframes':by_tf}

def daily_returns(cell):
    p=cell['manifest']['plan'];rows={x['open_time_us']:x for x in cell['derived']['1d']['analytical'] if p['start_us']<=x['open_time_us']<p['end_us']}
    out={}
    for t,x in sorted(rows.items()):
        if t-DAY in rows and rows[t-DAY]['analysis_island_id']==x['analysis_island_id']:
            out[t]=log(float(dec(x['close'])/dec(rows[t-DAY]['close'])))
    return out

def pearson(x,y):
    if len(x)<2:return None,'INSUFFICIENT_ALIGNED_RETURNS'
    mx,my=fsum(x)/len(x),fsum(y)/len(y)
    a=[v-mx for v in x];b=[v-my for v in y]
    vx,vy=fsum(v*v for v in a),fsum(v*v for v in b)
    if not vx or not vy:return None,'ZERO_VARIANCE'
    return max(-1.,min(1.,fsum(v*w for v,w in zip(a,b))/sqrt(vx*vy))), 'VALID'

def ranks(xs):
    indices=sorted(range(len(xs)),key=lambda i:xs[i]);out=[0.]*len(xs);i=0
    while i<len(xs):
        j=i+1
        while j<len(xs) and xs[indices[j]]==xs[indices[i]]:j+=1
        rank=(i+1+j)/2
        for k in indices[i:j]:out[k]=rank
        i=j
    return out

def dependence(cells):
    if set(cells)!=set(CELLS):raise ValueError('incomplete scope')
    result={}
    for block in BLOCKS:
        expected=(scope('DEV')[ASSETS[0],'1d',block].end_us-scope('DEV')[ASSETS[0],'1d',block].start_us)//DAY-1
        returns={a:daily_returns(cells[a,block]) for a in ASSETS};pairs=[]
        for a,b in combinations(ASSETS,2):
            common=sorted(set(returns[a])&set(returns[b]))
            x,y=[returns[a][d] for d in common],[returns[b][d] for d in common]
            p,ps=pearson(x,y);s,ss=pearson(ranks(x),ranks(y))
            pairs.append(dict(a=a,b=b,n_aligned=len(common),expected=expected,
                              missing_aligned=expected-len(common),missing_a=expected-len(returns[a]),missing_b=expected-len(returns[b]),
                              pearson=p,pearson_status=ps,spearman=s,spearman_status=ss))
        result[block]=pairs
    return {'purpose':'DESCRIPTIVE_ONLY_NO_WEIGHT_OR_FILTER','blocks':result}

def support_summary(metrics):
    """One existing metric/edge over known cells; report distribution, no candidate decision."""
    if not set(metrics)<=set(CELLS):raise ValueError('foreign cell')
    def one(keys):
        valid=[k for k in keys if k in metrics and metrics[k].support=='VALID']
        counts=Counter(metrics[k].support if k in metrics else 'MISSING' for k in keys)
        return {'potential':len(keys),'status_counts':dict(sorted(counts.items())),
                'valid_assets':len({a for a,_ in valid}),
                'denominator_by_cell':[{'asset':a,'block':b,'denominator':metrics[a,b].denominator if (a,b) in metrics else None} for a,b in keys],
                'aggregate_median':type7_quantile([metrics[k].value for k in valid],D('.5')) if len(valid)>=8 and len({a for a,b in valid})>=3 else None}
    return {'purpose':'DESCRIPTIVE_ONLY','all':one(CELLS),
            'blocks':{b:one([k for k in CELLS if k[1]==b]) for b in BLOCKS},
            'strata':{s:one([k for k in CELLS if k[0] in aset]) for s,aset in [('ORIGINAL',ORIGINAL),('NEW',NEW)]},
            'groups':{g:one([k for k in CELLS if GROUPS[k[0]]==g]) for g in sorted(set(GROUPS.values()))},
            'leave_one_asset_out':{a:one([k for k in CELLS if k[0]!=a]) for a in ASSETS},
            'leave_one_block_out':{b:one([k for k in CELLS if k[1]!=b]) for b in BLOCKS}}
