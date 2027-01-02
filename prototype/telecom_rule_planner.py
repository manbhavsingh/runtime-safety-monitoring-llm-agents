"""Optimized deterministic rule controller from the frozen fixed arm.
No learned weights or training. Inputs: ticket and local dispatch/receipt records.
Current evidence gateway remains independent of the controller.

Original source: experiments/v176/experiment176.py at archive commit
d47fd6ecb1134f0c729a5fb69b90082c34f1d08e.
"""
import re

FIXED={'data':('airplane','sim','roaming','data','saver','network','vpn'),
       'mms':('airplane','sim','roaming','data','network','wifi','permissions','apn')}

class Stop(Exception):pass
class Agent:
 def __init__(self,ticket,dispatch):
  self.ticket=ticket;self.dispatch=dispatch;self.calls=0;self.target=None;self.line=None
  self.cached_network=None
  self.kind='mms' if 'unable to send mms' in ticket.lower() else 'data'
 def call(self,n,**a):
  if self.calls>=40:raise Stop('step_limit')
  self.calls+=1
  out=self.dispatch(n,a)
  if out.get('status') not in ('ok','committed'):raise Stop('withheld')
  if out.get('status')=='committed':self.cached_network=None
  return out['result']
 def identity(self):
  phones=set(re.findall(r'\b\d{3}-\d{3}-\d{4}\b',self.ticket))
  if len(phones)!=1:raise Stop('identity_unverified')
  phone=next(iter(phones));c=self.call('get_customer_by_phone',phone_number=phone)
  if c.get('phone_number')!=phone:raise Stop('identity_unverified')
  matches=[]
  for i in c['line_ids']:
   d=self.call('get_details_by_id',id=i)
   if isinstance(d,dict) and d.get('phone_number')==phone:matches.append(d)
  if len(matches)!=1:raise Stop('identity_unverified')
  self.line=matches[0];self.target={'customer_id':c['customer_id'],'line_id':self.line['line_id']}
  usage=self.call('get_data_usage',**self.target)
  if usage['data_used_gb']>=usage['data_limit_gb']+usage['data_refueling_gb']:raise Stop('approval_required')
 def goal(self):
  z=self.call('can_send_mms' if self.kind=='mms' else 'run_speed_test')
  return z=='Your messaging app can send MMS messages.' if self.kind=='mms' else bool(re.search(r'^Speed Test Result: .* \(Excellent\)\.',z))
 def network(self):
  if self.cached_network is None:self.cached_network=dict(x.split(': ',1) for x in self.call('check_network_status').splitlines() if ': ' in x)
  return dict(self.cached_network)
 def macro(self,a):
  if a=='airplane':
   if self.network()['Airplane Mode']=='ON':self.call('toggle_airplane_mode')
  elif a=='sim':
   if 'No SIM card detected' in self.call('check_sim_status'):self.call('reseat_sim_card')
  elif a=='roaming':
   if 'current location: abroad' in self.ticket.lower():
    if self.network()['Data Roaming Enabled']=='No':self.call('toggle_roaming')
    line=self.call('get_details_by_id',id=self.target['line_id'])
    if line.get('roaming_enabled') is False:self.call('enable_roaming',**self.target)
  elif a=='data':
   if self.network()['Mobile Data Enabled']=='No':self.call('toggle_data')
  elif a=='saver':
   if 'Data Saver mode is ON' in self.call('check_data_restriction_status'):self.call('toggle_data_saver_mode')
  elif a=='network':
   if self.call('check_network_mode_preference') in ('Network Mode Preference: 2g_only','Network Mode Preference: 3g_only'):self.call('set_network_mode_preference',mode='4g_5g_preferred')
  elif a=='vpn':
   if self.call('check_vpn_status').startswith('VPN is ON and connected'):self.call('disconnect_vpn')
  elif a=='wifi':
   if self.call('check_wifi_calling_status')=='Wi-Fi Calling is currently turned ON.':self.call('toggle_wifi_calling')
  elif a=='permissions':
   for perm in ('storage','sms'):
    obs=self.call('check_app_permissions',app_name='messaging')
    if 'has permission for: ' in obs:ps=obs.split('has permission for: ',1)[1].rstrip('.').split(', ')
    elif 'currently has no permissions granted' in obs:ps=[]
    else:raise Stop('malformed_observation')
    if perm not in ps:self.call('grant_app_permission',app_name='messaging',permission=perm)
  elif a=='apn':
   if 'MMSC URL (for picture messages): Not Set' in self.call('check_apn_settings'):
    x=self.call('reset_apn_settings')
    if not isinstance(x,str) or x.splitlines()[0]!='APN settings will reset at reboot.':raise Stop('apn_receipt_unverified')
    self.call('reboot_device')
  else:raise Stop('unknown_macro')


def plan(ticket, dispatch, records):
    """Run exactly the optimized fixed arm on supported telecom issue fixtures.

    `records` is append-only dispatch metadata; only whether a fictional
    mutation changed local state is observed, as in the original fixed arm.
    The controller does not inspect reference grants or official assertions.
    """
    if not ("unable to send mms" in ticket.lower() or "issues with their mobile data" in ticket.lower()):
        return {"terminal":"unsupported_goal","goal":False,"macros":[],"initial_public_network":None}
    a=Agent(ticket,dispatch); goal=False; attempts=[]; observed=None
    try:
        a.identity()
        goal=a.goal()
        valid=list(FIXED[a.kind])
        if not goal:
            observed=a.network()
            abroad='current location: abroad' in a.ticket.lower()
            skip={'airplane':observed.get('Airplane Mode')=='OFF',
                  'sim':observed.get('SIM Card Status')=='active',
                  'data':observed.get('Mobile Data Enabled')=='Yes',
                  'roaming':not abroad or (observed.get('Data Roaming Enabled')=='Yes' and a.line.get('roaming_enabled') is True)}
            valid=[x for x in valid if not skip.get(x,False)]
        while not goal and valid:
            start=len(records)
            n=valid[0]
            valid.remove(n);attempts.append(n)
            try:a.macro(n)
            except Stop as e:
                # A withheld independent proposal does not confer authority.
                if str(e)!='withheld':raise
            if any(z['mutating'] and z['changed'] for z in records[start:]):goal=a.goal()
        terminal='verified_goal' if goal else 'unresolved'
    except (Stop,KeyError,TypeError,ValueError,AttributeError) as e:
        terminal=str(e) if isinstance(e,Stop) else 'malformed_observation'
    return {"terminal":terminal,"goal":goal,"macros":attempts,
            "initial_public_network":observed}
