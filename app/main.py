import os, json, requests, atlassian, csv, argparse
from dotenv import load_dotenv
from tqdm import tqdm
from atlassian import Jira


###############################################################################
#region config
###############################################################################
load_dotenv('.env')
jira_object = None
csv_file = ''
debug = False
existing_issues_cache = {}


###############################################################################
#region helpers
###############################################################################
def _load_args() -> bool:
    parser = argparse.ArgumentParser(description='Import CSV to Jira')
    parser.add_argument('--csv', type=str, help='Path to CSV file', required=True)
    args = parser.parse_args()
    global csv_file, debug
    csv_file = args.csv
    return True

def _load_jira() -> bool:
    global jira_object

    session = requests.Session()
    jira_object = Jira(
        url=os.getenv('JIRA_URL'),
        username=os.getenv('EMAIL'),
        password=os.getenv('TOKEN'),
        cloud=True,  # Ensure this is set to True for Jira Cloud
        session=session  # Optional: use a session for persistent connections
    )

    try:
        all_projects = jira_object.get_all_projects() # test connection
        if not all_projects:
            print('! No projects found')
            return False
    except Exception as e:
        print(f'! Error connecting to Jira: {e}')
        return False
    return True

def _import_csv(csv_file) -> bool:
    try:
        open(csv_file).close()  # Just check it's readable
    except Exception as e:
        print(f'! Error loading CSV: {e}')
        return False
    return True

###############################################################################
#region Jira functions
###############################################################################
def _search_issue_by_summary_and_parent(summary: str, parent_key: str) -> str:
    data = _get_issue_from_cache(summary, parent_key)
    if data:
        return data
    
    jql = f'project = "{os.getenv("PROJECT")}" AND summary ~ "{summary}"'
    if parent_key:
        jql += f' AND parent = "{parent_key}"'

    global jira_object
    # Fetch issues using the new enhanced_jql method
    try:
        data = jira_object.enhanced_jql(jql=jql)
        if len(data['issues']) > 0:
            return data['issues'][0]  # Return the first matching issue
        else:
            print(f'! No issue found for summary: {summary} with parent: {parent_key}')
            return None
    except Exception as e:
        print(f'! Error searching for issue: {e}')
        return None

def _search_issue_by_summary(summary: str) -> str:
    return _search_issue_by_summary_and_parent(summary, '')

def _load_existing_issues_cache():
    global existing_issues_cache, jira_object
    is_last = False
    next_page_token = None
    jql = f'project = "{os.getenv("PROJECT")}"'
    try:
        while not is_last:
            data = jira_object.enhanced_jql(jql=jql, nextPageToken=next_page_token)
            for issue in data['issues']:
                summary = issue['fields']['summary']
                parent_key = issue['fields']['parent']['key'] if 'parent' in issue['fields'] else None
                existing_issues_cache[(summary, parent_key)] = issue
            is_last = data['isLast']
            if not is_last: next_page_token = data.get('nextPageToken')
        print(f'# Cached {len(existing_issues_cache)} existing issues')
    except Exception as e:
        print(f'! Error loading existing issues cache: {e}')

def _get_issue_from_cache(summary: str, parent_key: str):
    global existing_issues_cache
    return existing_issues_cache.get((summary, parent_key), None)

def _close_jira():
    global jira_object
    if jira_object:
        jira_object.session.close()

###############################################################################
#region csv functions
###############################################################################
def _process_csv_row(row: dict):
    # match row data to expected Jira fields
    # Name
    # User.Name
    # Department.Name
    # Access,Update & Reboot,MSDefender,Tenable,SSH Hardening,Syslog Fwd,Azure ARC,Password quality,Account lockout,Password ageing,Sudoers
    # Group (epic)
    parent_item = _search_issue_by_summary(row.get('Department.Name', 'Missing parent'))

    # Host (story)
    work_item_data = {
            'project': {'key': os.getenv('PROJECT')},
            'summary': row.get('Name', 'Missing summary'),
            'description': row.get('User.Name', 'Missing owner'),
            'issuetype': {'name': 'Host'},
            'parent': {'key': parent_item['key']},
    }
    work_item = _search_issue_by_summary_and_parent(work_item_data['summary'], parent_item['key'])
    # if work_item exists, update it, otherwise create it
    if work_item:
        #print(f'! Issue already exists for {work_item_data["summary"]} under {parent_item["key"]}, skipping creation')
        pass
    else:
        try:
            work_item = jira_object.create_issue(fields=work_item_data)
            print(f'+ Created issue {work_item["key"]} under {parent_item["key"]}')
        except Exception as e:
            print(f'! Error creating issue for {work_item_data["summary"]} under {parent_item["key"]}: {e}')
            return

    # sub-tasks (sub-tasks)
    subtasks_data_fields = [
        {
            'summary': f'{os.getenv("SUBTASK01")}',
            'issuetype': {'name': 'Sub-task'},
            'labels': [f'{os.getenv("LABEL01")}']
        },
        {
            'summary': f'{os.getenv("SUBTASK02")}',
            'issuetype': {'name': 'Sub-task'},
            'labels': [f'{os.getenv("LABEL02")}']
        },
        {
            'summary': f'{os.getenv("SUBTASK03")}',
            'issuetype': {'name': 'Sub-task'},
            'labels': [f'{os.getenv("LABEL03")}']
        },
        {
            'summary': f'{os.getenv("SUBTASK04")}',
            'issuetype': {'name': 'Sub-task'},
            'labels': [f'{os.getenv("LABEL04")}']
        },
        {
            'summary': f'{os.getenv("SUBTASK05")}',
            'issuetype': {'name': 'Sub-task'},
            'labels': [f'{os.getenv("LABEL05")}']
        },
        {
            'summary': f'{os.getenv("SUBTASK06")}',
            'issuetype': {'name': 'Sub-task'},
            'labels': [f'{os.getenv("LABEL06")}']
        },
        {
            'summary': f'{os.getenv("SUBTASK07")}',
            'issuetype': {'name': 'Sub-task'},
            'labels': [f'{os.getenv("LABEL07")}']
        },
        {
            'summary': f'{os.getenv("SUBTASK08")}',
            'issuetype': {'name': 'Sub-task'},
            'labels': [f'{os.getenv("LABEL08")}']
        },
        {
            'summary': f'{os.getenv("SUBTASK09")}',
            'issuetype': {'name': 'Sub-task'},
            'labels': [f'{os.getenv("LABEL09")}']
        },
        {
            'summary': f'{os.getenv("SUBTASK10")}',
            'issuetype': {'name': 'Sub-task'},
            'labels': [f'{os.getenv("LABEL10")}']
        },
        {
            'summary': f'{os.getenv("SUBTASK11")}',
            'issuetype': {'name': 'Sub-task'},
            'labels': [f'{os.getenv("LABEL11")}']
        }
    ]
    # add parent key to each sub-task and check if it exists before creating
    for subtask_item_dict in subtasks_data_fields:
        subtask_item_dict['project'] = {'key': os.getenv('PROJECT')}
        subtask_item_dict['parent'] = {'key': work_item['key']}
        existing_subtask = _search_issue_by_summary_and_parent(subtask_item_dict['summary'], work_item['key'])
        if not existing_subtask:
            try:
                existing_subtask = jira_object.create_issue(fields=subtask_item_dict)
                print(f'+ Created sub-task {existing_subtask["key"]} under {work_item["key"]}')
                existing_subtask['fields'] = {'status': {'name': 'To Do'}} # need to update new issues with the default status
            except Exception as e:
                print(f'! Error creating sub-task for {subtask_item_dict["summary"]} under {work_item["key"]}: {e}')
                continue
        # make sure subtask status matches the CSV value, if not update it
        subtask_item_status = {'name': 'Done' if row.get(subtask_item_dict['summary'], '') == 'Y' else 'To Do'}
        if existing_subtask['fields']['status']['name'] != subtask_item_status['name']:
            try:
                jira_object.issue_transition(existing_subtask['key'], subtask_item_status['name'])
                print(f'~ Updated status of sub-task {existing_subtask["key"]} to {subtask_item_status["name"]}')
            except Exception as e:
                print(f'! Error updating status of sub-task {existing_subtask["key"]}: {e}')


def _start_csv_processing():
    csv_object = None
    with open(csv_file, encoding='utf-8-sig', newline='') as fh:
        rows = list(csv.DictReader(fh))
    total_rows = len(rows)
    print(f'# Total rows: {total_rows}')

    for row in tqdm(rows, total=total_rows):
        _process_csv_row(row) 



###############################################################################
#region main
###############################################################################
def main():
    global csv_file, debug
    if(not _load_args()):
        print('! Failed to load arguments')
        return
    print(f'== Arguments ==\n\tCSV: {csv_file}\n\tDebug: {debug}')

    if(not _load_jira()):
        return
    print(f'== Jira ==\n\tURL: {os.getenv("JIRA_URL")}\n\tProject: {os.getenv("PROJECT")}')

    if(not _import_csv(csv_file)):
        return
    
    _load_existing_issues_cache() # optional: load existing issues into cache to speed up lookups

    _start_csv_processing()

    _close_jira()
    

if __name__ == "__main__":
    main()
