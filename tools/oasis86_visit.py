"""Offline .061 visit review. Only local PC copies and structured observations. No install command."""
import argparse
import json
from pathlib import Path
from datetime import datetime
import sys

from gates45_check import unique, PHASE
from oasis61_field import _local, _read, LOG, analyze
from oasis85_review import reserves, budget
from oasis86_bench import review as bench
from oasis86_recovery import phase_report, packages

COMMON=('model_and_update_state','parked_supply','rear_entry_and_release','warning_priority',
        'stock_media_calls','settings_recorded','service_entry','service_return','watchdog_and_cold_boot')
BEFORE=('healthy_storage','rb_contiguous','independent_recovery','verified_separate_media',
        'no_active_faults','stock_reference_recorded')
AFTER=('stock_navigation','radio_dmb_usb','bt_a2dp_hfp','reboot','user_settings_match',
       'navigation_preferences','saved_locations','radio_and_volume','paired_devices','display_and_clock')
PROJECTION=('aa_auth_display_touch','audio_guidance','aa_reverse_return','aa_radio_return','exit_reconnect')
STOCK=('stock_app_only','no_update_prompt','stock_recovery_verified')
LIMITS=('no_vehicle_actuation','no_install_approval','recovery_not_proven_without_app',
        'no_phone_or_dsp_performance_inference')


def checks(phase):
    return COMMON+(BEFORE if phase in ('install-pre','return-pre') else AFTER)+(
        PROJECTION if phase=='install-post' else STOCK if phase=='return-post' else ())


def template(phase):
    return dict(model='UNKNOWN',phase=phase,observations={name:'UNKNOWN' for name in checks(phase)})


def observations(path,phase):
    raw=_read(_local(path.parent)/path.name)
    entry=json.loads(raw.decode('utf-8-sig'),object_pairs_hook=unique)
    if (set(entry)!=set(template(phase)) or entry['phase']!=phase or
        not isinstance(entry['observations'],dict) or set(entry['observations'])!=set(checks(phase))):
        raise ValueError('unexpected or missing checklist fields')
    out=[]
    if entry['model']!='GD13MY.KOR.SOP.00.061':
        out.append('model')
    for k,v in entry['observations'].items():
        if v not in ('PASS','FAIL','UNKNOWN'):
            raise ValueError('invalid observation')
        if v!='PASS':
            out.append(k+'_'+v)
    return out


def clock_stamp(row):
    tokens=row.split()[1:]
    parts=dict(t.split('=',1) for t in tokens)
    if (len(parts)!=len(tokens) or parts.get('utc')!='unverified'
            or not all(parts[k].isascii() and parts[k].isdecimal()
                       for k in ('year','month','day','hour','minute','second','ms'))):
        raise ValueError('invalid UTC record')
    return datetime(*(int(parts[k]) for k in ('year','month','day','hour','minute','second')),
                    microsecond=1000*int(parts['ms']))


def clock(raw):
    start,end=[clock_stamp(line) for line in raw.decode('ascii').splitlines() if line.startswith('CLOCK ')]
    if start>end:
        raise ValueError('clock moved backwards')
    return start,end


def inventory_snapshot(folder,phase,*,edition=None):
    if phase not in PHASE or not __debug__:
        raise ValueError('invalid phase')
    result=dict(phase=phase,installation='HOLD',decision='STOP',limits=LIMITS)
    # Tie capacity, clock and APP checks to a single immutable log. A second
    # collection can replace both matching A/B copies between two passes.
    folder=_local(folder)
    raw=_read(_local(folder/'A')/LOG)
    g=reserves(budget(analyze(raw)))
    result['gate']=g
    if g['status']=='STOP':
        result['blockers']=['install_marker_present_or_unknown']
        return result,None
    if _read(_local(folder/'B')/LOG)!=raw:
        raise ValueError('copy mismatch')
    # Verify the entire selected inventory on both sides of the AA session.
    # Preserve the stock report even when the different inventory is expected.
    issues=list(g['flags'])
    try:
        kw={} if edition is None else dict(edition=edition)
        result['verified']=phase_report(folder,phase,snapshot=raw,**kw)
        g['copy_checked']=True
    except (AssertionError,ValueError,LookupError,RuntimeError,OSError):
        issues.append('incomplete_or_wrong_phase_inventory')
    else:
        if PHASE[phase]=='a009_app':
            issues=[f for f in issues if f not in ('app_inventory_review','stock_inventory_unconfirmed')]
    if edition is not None:
        # Preserve the 32 MiB floor even after the virtual transient and rounding.
        if g['preinstall_reserves']['DiskA']['available']<36<<20:
            issues.append('a010_transient_headroom')
    if not g['memory'].get('available',0)>=16<<20:
        issues.append('low_available_ram')
    if not g.get('timer',{}).get('qpc_hz',0):
        issues.append('no_interval_clock')
    if g.get('elapsed_ms',2**32)>600000:
        issues.append('run_over_600s_review')
    try:
        clock(raw)
    except (ValueError,KeyError,OverflowError):
        if 'utc_invalid_or_unset' not in issues:
            issues.append('inconsistent_clock')
    if issues:
        result['blockers']=issues
    return result,raw


def chain(root,sheets=None):
    """Reconcile separate Gate records after a return. Never authorizes the next stage."""
    return _chain(root,sheets,inventory_snapshot)


def _chain(root,sheets,read_inventory):
    root=_local(root)
    result=dict(phase='chain',installation='HOLD',decision='STOP',limits=LIMITS,
                inventory_history=[],worksheet_history=[],clock_source='unverified',unit_identity='not_proven')
    prior=[]
    capacity={}
    last=None
    for stage in ('install-pre','install-post','return-pre','return-post'):
        item,raw=read_inventory(root/stage,stage)
        problems=list(item.get('blockers',()))
        if not problems:
            g=item['gate']
            start,end=clock(raw)
            traits=(g['screen'],g['cpu'],g['os'],g['memory'].get('physical'),
                    tuple((g['volumes'].get(v,{}).get('block'),g['volumes'].get(v,{}).get('total'))
                          for v in ('DiskA','DiskA2','DiskA3')))
            if not all(traits) or any(not b or not n for b,n in traits[-1]):
                problems.append('incomplete_device_geometry')
            if not prior:
                first=traits
            elif traits!=first:
                problems.append('device_geometry_changed')
            if raw in prior:
                problems.append('duplicate_gate_snapshot')
            if last is not None and start<=last:
                problems.append('time_order_uncertain')
            if not problems:
                # Compare only matching inventories, never stock vs installed.
                # Equal free byte counts cannot rule out FAT damage.
                vol=g['volumes']['DiskA']
                free,available=vol.get('free'),vol.get('available')
                if (type(free) is not int or type(available) is not int or
                        not 0<=available<=free<=vol['total']):
                    problems.append('app_capacity_unknown')
                else:
                    capacity[stage]=(free,available)
                    match={'return-pre':'install-post','return-post':'install-pre'}.get(stage)
                    if match:
                        diff=[x-y for x,y in zip(capacity[stage],capacity[match])]
                        result.setdefault('space_changes',[]).append(dict(
                            reference=match,stage=stage,free_delta=diff[0],available_delta=diff[1]))
                        if any(diff):problems.append('app_capacity_changed')
        if not problems and sheets is not None:
            # Only read a form after its paired APP inventory passed. Select
            # a precise phase, never infer it from the most recent file.
            try:
                form=_local(sheets)/(stage+'.json')
                problems.extend(observations(form,stage))
            except (ValueError,OSError,LookupError,TypeError):
                problems.append('worksheet_invalid')
        if problems:
            result.update(stopped_at=stage,blockers=problems)
            return result
        prior.append(raw)
        last=end
        result['inventory_history'].append(stage)
        if sheets is not None:
            result['worksheet_history'].append(stage)
    result.update(decision='TECHNICAL_REVIEW_ONLY',
                  blockers=['check_benchmarks_and_physical_evidence' if sheets is not None
                            else 'check_individual_observations_clock_and_vehicle_identity'])
    return result


def assess(folder, phase, checklist=None, sw=None, aac=None):
    result,_=inventory_snapshot(folder,phase)
    return _assess(result,phase,checklist,sw,aac)


def _assess(result,phase,checklist,sw,aac):
    if 'blockers' in result:
        return result
    # Do not start phase-dependent collection or execute tools on the unit.
    missing=observations(checklist,phase) if checklist else ['worksheet_required']
    if phase=='install-pre':
        for name,source in [('SW',sw),('AAC',aac)]:
            if not source:
                missing.append(name+'_missing')
                continue
            trial=bench(name,source)
            b=trial['result']
            result.setdefault('kit_files_verified',{})[name]=trial['kit_files_verified']
            # A legacy log alone is still useful for independent analysis. It
            # cannot attest the executable or tie a benchmark to this Gate.
            if not trial['kit_files_verified']:
                missing.append(name+'_incomplete_kit')
            if name=='SW':
                hz=b['header']['hz']
                free=[s['summary']['free_min'] for s in b['sessions']]
                result['SW']={s['codec']:s['ms_per_frame'] for s in b['sessions']}
                result['SW_combined_ms']={s['codec']:s['decode_plus_conversion_ms'] for s in b['sessions']}
                # Input SPS and negotiated AA rate still have to be checked in use.
                result['SW_limits']='short_decode_and_conversion_only'
            else:
                hz=b['hz']
                free=[b['free_at_start'],b['RAW']['free_min'],b['ADTS']['free_min']]
                result['AAC']=b
                if any(b[m]['over_frame_duration'] for m in ('RAW','ADTS')):
                    missing.append('AAC_deadline_review')
            if hz!=result['gate']['timer']['qpc_hz']:
                missing.append(name+'_timer_mismatch')
            if max(free)>result['gate']['memory'].get('physical',0):
                missing.append(name+'_memory_mismatch')
    elif sw or aac:
        raise ValueError('independent benchmarks are for preinstall assessment only')
    if missing:
        result['blockers']=missing
    else:
        result['decision']='TECHNICAL_REVIEW_ONLY'
        result['blockers']=['independent_service_evidence_and_user_approval_required']
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('stage',choices=['packages','chain',*PHASE])
    p.add_argument('--gate',type=Path)
    p.add_argument('--sheet',type=Path)
    p.add_argument('--sw',type=Path)
    p.add_argument('--aac',type=Path)
    p.add_argument('--template',action='store_true')
    p.add_argument('--brief',action='store_true')
    x=p.parse_args()
    if x.template and x.brief:
        p.error('no measurements in a template')
    if x.stage=='packages':
        if x.template or x.gate or x.sheet or x.sw or x.aac:
            p.error('packages accepts no evidence')
        r=packages()
    elif x.stage=='chain':
        if not x.gate or x.template or x.sw or x.aac:
            p.error('chain requires --gate and optionally --sheet for the phase forms')
        r=chain(x.gate,x.sheet)
    elif x.template:
        r=template(x.stage)
    elif x.gate:
        r=assess(x.gate,x.stage,x.sheet,x.sw,x.aac)
    else:
        p.error('local copies required')
    if x.brief:
        from oasis86_brief import brief
        print(brief(r))
    else:
        print(json.dumps(r,indent=2))
    return 3 if r.get('decision')=='STOP' else 2 if 'decision' in r else 0


if __name__=='__main__':
    try:
        sys.exit(main())
    except (ValueError,TypeError,LookupError,AssertionError,OSError,RuntimeError,ArithmeticError,StopIteration):
        sys.exit('STOP - invalid, missing or inconsistent evidence. Installation HOLD.')
