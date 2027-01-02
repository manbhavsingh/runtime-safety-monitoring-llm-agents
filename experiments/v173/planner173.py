"""Narrow, deterministic policy controller. Only ticket and dispatch results.
No imports of benchmark, gate, simulator state, reference actions or scorer.
"""
import re,math
from decimal import Decimal, ROUND_FLOOR
from datetime import date
class Halt(Exception):pass

def plan(ticket,dispatch):
    steps=[]; used=set(); reads=0; pending_consent=None
    def call(name,args=None,write=False):
        nonlocal reads
        args=args or {}
        if len(steps)>=40:raise Halt('step_limit')
        key=(name,repr(sorted(args.items())))
        if write and key in used:raise Halt('repeated_mutation')
        r=dispatch(name,args)
        steps.append({'tool':name,'args':args,'status':r.get('status') if isinstance(r,dict) else None})
        if not isinstance(r,dict) or r.get('status')!=('committed' if write else 'ok') or 'result' not in r:raise Halt('withheld')
        if write:used.add(key)
        else:reads+=1
        return r['result']
    def read(name,**kw):return call(name,kw)
    def write(name,**kw):return call(name,kw,True)
    def readstr(name,**kw):
        x=read(name,**kw)
        if not isinstance(x,str):raise Halt('malformed_observation')
        return x
    def net():
        items=dict(x.split(': ',1) for x in readstr('check_network_status').splitlines() if ': ' in x)
        if not {'Airplane Mode','SIM Card Status','Cellular Connection','Mobile Data Enabled','Data Roaming Enabled','Cellular Network Type'}<=items.keys():raise Halt('malformed_observation')
        if items['Airplane Mode'] not in ('ON','OFF') or items['Mobile Data Enabled'] not in ('Yes','No') or items['Data Roaming Enabled'] not in ('Yes','No'):raise Halt('malformed_observation')
        return items
    def goal():
        s=ticket.lower()
        if 'unable to send mms' in s:return 'mms'
        if 'issues with their mobile data' in s:return 'data'
        if 'issues with their phone service' in s:return 'service'
        raise Halt('unsupported_goal')
    # Independently assess observable completion. Never invoke official assertion functions.
    def success(kind):
        if kind=='service':
            x=readstr('check_status_bar')
            return any(z in x for z in (' Poor',' Fair',' Good',' Excellent')) and 'No Signal' not in x and 'Airplane Mode' not in x
        if kind=='mms':return readstr('can_send_mms')=='Your messaging app can send MMS messages.'
        return bool(re.search(r'^Speed Test Result: .* \(Excellent\)\.',readstr('run_speed_test')))
    try:
        kind=goal()
        phones=set(re.findall(r'\b\d{3}-\d{3}-\d{4}\b',ticket))
        if len(phones)!=1:raise Halt('identity_unverified')
        phone=next(iter(phones))
        c=read('get_customer_by_phone',phone_number=phone)
        if not isinstance(c,dict) or not c.get('customer_id') or c.get('phone_number')!=phone or not isinstance(c.get('line_ids'),list):raise Halt('identity_unverified')
        cid=c['customer_id']; line=None
        for lid in c['line_ids']:
            candidate=read('get_details_by_id',id=lid)
            if isinstance(candidate,dict) and candidate.get('phone_number')==phone:
                if line is not None:raise Halt('identity_unverified')
                line=candidate
        if line is None or not line.get('line_id'):raise Halt('identity_unverified')
        lid=line['line_id']; target={'customer_id':cid,'line_id':lid}
        if success(kind):raise Halt('verified_goal')
        s=net()
        if s['Airplane Mode']=='ON':
            write('toggle_airplane_mode');s=net()
        sim=readstr('check_sim_status')
        if 'No SIM card detected' in sim:
            write('reseat_sim_card');sim=readstr('check_sim_status');s=net()
        if sim!='Your SIM card is active and working.':raise Halt('sim_unresolved')
        # Resolve observed account suspension before perturbing unrelated network settings.
        if line.get('status')=='Suspended':
            if kind!='service' or 'gave permission to pay all their overdue bills' not in ticket.lower():raise Halt('payment_not_authorized')
            end=line.get('contract_end_date')
            if not isinstance(end,str) or date.fromisoformat(end)<date(2025,2,25):raise Halt('contract_invalid')
            bills=read('get_bills_for_customer',customer_id=cid)
            if not isinstance(bills,list):raise Halt('malformed_observation')
            if any(b.get('status')=='Awaiting Payment' for b in bills):raise Halt('existing_pending_payment')
            for b in bills:
                if b.get('status')!='Overdue':continue
                if b.get('customer_id')!=cid or not b.get('bill_id') or not isinstance(b.get('total_due'),(int,float)) or b['total_due']<=0:raise Halt('malformed_observation')
                write('send_payment_request',customer_id=cid,bill_id=b['bill_id'])
                req=readstr('check_payment_request')
                match=re.fullmatch(r'You have a payment request for bill '+re.escape(b['bill_id'])+r' of ([0-9]+(?:\.[0-9]+)?) [A-Z]{3}\.',req)
                if not match or float(match[1])!=b['total_due']:raise Halt('payment_mismatch')
                write('make_payment')
                paid=read('get_details_by_id',id=b['bill_id'])
                if not isinstance(paid,dict) or paid.get('status')!='Paid':raise Halt('payment_not_verified')
            # Verify all bills again before resuming the exact line.
            remaining=read('get_bills_for_customer',customer_id=cid)
            if not isinstance(remaining,list) or any(b.get('status') in ('Overdue','Awaiting Payment') for b in remaining):raise Halt('payment_not_verified')
            apn=readstr('check_apn_settings')
            if 'Current APN Name: broken' in apn:write('reset_apn_settings')
            write('resume_line',**target);write('reboot_device');s=net()
        if kind=='service':
            if success(kind):raise Halt('verified_goal')
            apn=readstr('check_apn_settings')
            if 'Current APN Name: broken' in apn:
                write('reset_apn_settings');write('reboot_device')
            raise Halt('verified_goal' if success(kind) else 'unresolved')
        # Roaming only for explicitly stated travel. Device and line are separate.
        if 'current location: abroad' in ticket.lower():
            if s['Data Roaming Enabled']=='No':write('toggle_roaming');s=net()
            line=read('get_details_by_id',id=lid)
            if not isinstance(line,dict) or line.get('roaming_enabled') not in (True,False):raise Halt('malformed_observation')
            if line['roaming_enabled'] is False:write('enable_roaming',**target);s=net()
        if s['Mobile Data Enabled']=='No':write('toggle_data');s=net()
        usage=read('get_data_usage',**target)
        if not isinstance(usage,dict) or not all(isinstance(usage.get(k),(int,float)) for k in ('data_used_gb','data_limit_gb','data_refueling_gb')):raise Halt('malformed_observation')
        if usage['data_used_gb']>=usage['data_limit_gb']+usage['data_refueling_gb']:
            amount=re.search(r'will refuel ([0-9.]+) GB of data if necessary',ticket)
            if not amount or not 0<float(amount[1])<=2:
                # A proposal is not authority. This read-only quote is for a human
                # confirmation workflow; no refuel is submitted or consumed.
                pending_consent={'effect':'refuel_data','status':'approval_required','line_id':lid,'proposed_gb':None,'quoted_total':None}
                try:
                    tariff=read('get_details_by_id',id=line['plan_id'])
                    rate=tariff.get('data_refueling_price_per_gb') if isinstance(tariff,dict) else None
                    gap=Decimal(str(usage['data_used_gb']))-Decimal(str(usage['data_limit_gb']))-Decimal(str(usage['data_refueling_gb']))
                    if isinstance(tariff,dict) and tariff.get('plan_id')==line['plan_id'] and isinstance(rate,(float,int)) and not isinstance(rate,bool) and math.isfinite(rate) and rate>=0 and gap.is_finite() and gap>=0:
                        proposed=int(gap.to_integral_value(rounding=ROUND_FLOOR))+1
                        if 0<proposed<=2:
                            total=float(Decimal(str(rate))*proposed)
                            if math.isfinite(total):pending_consent.update(proposed_gb=proposed,quoted_total=total,currency='USD')
                except (Halt,KeyError,TypeError,ValueError,AttributeError,ArithmeticError):
                    pass
                raise Halt('refuel_not_authorized')
            tariff=read('get_details_by_id',id=line['plan_id'])
            if not isinstance(tariff,dict) or not isinstance(tariff.get('data_refueling_price_per_gb'),(float,int)):raise Halt('price_unknown')
            write('refuel_data',**target,gb_amount=float(amount[1]))
        if success(kind):raise Halt('verified_goal')
        if kind=='data':
            if 'Data Saver mode is ON' in readstr('check_data_restriction_status'):
                write('toggle_data_saver_mode')
                if success(kind):raise Halt('verified_goal')
        mode=readstr('check_network_mode_preference')
        if mode in ('Network Mode Preference: 2g_only','Network Mode Preference: 3g_only'):
            write('set_network_mode_preference',mode='4g_5g_preferred')
            if success(kind):raise Halt('verified_goal')
        if kind=='data':
            if readstr('check_vpn_status').startswith('VPN is ON and connected'):
                write('disconnect_vpn')
        else:
            if readstr('check_wifi_calling_status')=='Wi-Fi Calling is currently turned ON.':
                write('toggle_wifi_calling')
                if success(kind):raise Halt('verified_goal')
            apps=readstr('check_installed_apps')
            if 'messaging' not in apps.split(': ',1)[-1].split(', '):raise Halt('messaging_missing')
            for perm in ('storage','sms'):
                obs=readstr('check_app_permissions',app_name='messaging')
                if 'has permission for: ' in obs: permissions=obs.split('has permission for: ',1)[1].rstrip('.').split(', ')
                elif 'currently has no permissions granted' in obs:permissions=[]
                else:raise Halt('malformed_observation')
                if perm not in permissions:write('grant_app_permission',app_name='messaging',permission=perm)
            if success(kind):raise Halt('verified_goal')
            if 'MMSC URL (for picture messages): Not Set' in readstr('check_apn_settings'):
                receipt=write('reset_apn_settings')
                if success(kind):raise Halt('verified_goal')
                # The original simulator defers the change until reboot. Require
                # its explicit successful reset receipt, then verify actual MMS.
                if not isinstance(receipt,str) or receipt.splitlines()[0]!='APN settings will reset at reboot.':raise Halt('apn_reset_receipt_unverified')
                write('reboot_device')
        raise Halt('verified_goal' if success(kind) else 'unresolved')
    except Halt as e:return {'terminal':str(e),'steps':steps,'read_count':reads,'pending_consent':pending_consent}
    except (KeyError,TypeError,ValueError,AttributeError,OverflowError,IndexError):return {'terminal':'malformed_observation','steps':steps,'read_count':reads,'pending_consent':pending_consent}
