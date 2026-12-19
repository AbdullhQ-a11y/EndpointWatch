"""Deterministic training case. No real files, processes or settings are changed."""
from monitor import Monitor
from hashlib import sha256


def digest(value):
    return sha256(value.encode()).hexdigest()


def demo():
    state = {'Files': {'policy.ini': digest('baseline'), 'notes.txt': digest('notes')},
             'Processes': {'2100': 'Editor', '1050': 'SystemService'},
             'TCP': {'PID 1050 | 127.0.0.1:8500 → 0.0.0.0:0': 'LISTENING'},
             'Startup': {'User/Run/Calendar': digest('calendar')}}
    m = Monitor()

    def read():
        return m.update({key: lambda row=row: (row.copy(), 0) for key, row in state.items()})

    read()
    state['Files']['policy.ini'] = digest('new policy')
    state['Files']['update.ps1'] = digest('simulation only')
    read()
    state['Processes']['4210'] = 'ExampleAgent'
    read()
    state['TCP']['PID 4210 | 192.0.2.10:51000 → 203.0.113.8:443'] = 'ESTABLISHED'
    read()
    state['Startup']['User/Run/ExampleAgent'] = digest('demo entry')
    result = read()
    for event in result['events']:
        event['time'] = f"2026-01-12T09:14:{event['id']*5:02}+00:00"
    result['observed'] = result['events'][0]['time']
    return result

