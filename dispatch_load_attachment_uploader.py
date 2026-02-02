#
# Examples of how to query and mutate data.
# To install required libraries, run: pip install gql[requests]
#


import os
import base64
import mimetypes

from glob import glob

from dotenv import load_dotenv
from gql import gql, Client
from gql.transport.requests import RequestsHTTPTransport

load_dotenv()


def fts_api_client(url: str, token: str | None = None) -> Client:
    headers = {} if not token else {
        'Authorization': f'Bearer {token}',
    }

    transport = RequestsHTTPTransport(url=url, headers=headers)

    return Client(transport=transport,
                  fetch_schema_from_transport=True)


def fts_api_authenticate(client: Client, email: str, password: str) -> str:
    result = client.execute(gql(
        # language=graphql
        '''
        mutation doAuthenticateWithCredentials($email: String!, $password: String!) {
            authenticateWithCredentials(authData: {
                email: $email,
                credentials: $password,
            }) {
                authToken {
                    token
                }
            }
        }
        '''),
        variable_values={
            'email': email,
            'password': password,
        },
    )

    return result['authenticateWithCredentials']['authToken']['token']


def find_dispatch_load_no(file_name: str) -> str:
    # TODO: Implement.
    return '1000031'


def fetch_dispatch_load_id_by_load_no(client, dispatch_load_no: str) -> str:
    query = gql(
        # language=graphql
        '''
        query queryDispatchLoad($dispatchLoadNo: String!) {
            dispatchLoads(filterLoadNo: $dispatchLoadNo) {
                id
            }
        }
        ''',
    )

    result = client.execute(query, variable_values={
        'dispatchLoadNo': dispatch_load_no,
    })

    return result['dispatchLoads'][0]['id']


def read_file_base64(file_name: str) -> str:
    with open(file_name, 'rb') as fp:
        return base64.b64encode(fp.read()).decode("ascii")


def upload_dispatch_load_attachment(client, dispatch_load_id: str, file_name: str) -> None:
    query = gql(
        # language=graphql
        '''
        mutation doCreateAttachedDocument($attachedDocumentData: AttachedDocumentInput!) {
            createAttachedDocument(attachedDocumentData: $attachedDocumentData) {
                attachedDocument {
                    id
                }
            }
        }
        ''',
    )

    client.execute(query, variable_values={
        'attachedDocumentData': {
            'dispatchLoadId': dispatch_load_id,
            'fileName': os.path.basename(file_name),
            'contentType': mimetypes.guess_type(file_name)[0] or 'application/octet-stream',
            'notes': '',
            'tags': [],
            'data': read_file_base64(file_name),
        },
    })


def main():
    print('AUTHENTICATING WITH FRESHTRACK CLOUD...')

    client = fts_api_client(os.environ['FTS_CLOUD_API_ENDPOINT_URL'])
    token = fts_api_authenticate(client, os.environ['FTS_CLOUD_API_USER_EMAIL'], os.environ['FTS_CLOUD_API_USER_PASSWORD'])

    client = fts_api_client(os.environ['FTS_CLOUD_API_ENDPOINT_URL'], token)

    for file_name in glob('./downloaded/**.*'):
        print(f'PROCESSING FILE {file_name}')

        dispatch_load_no = find_dispatch_load_no(file_name)

        print(f'FETCHING DISPATCH LOAD {dispatch_load_no}')
        dispatch_load_id = fetch_dispatch_load_id_by_load_no(client, dispatch_load_no)

        print(f'UPLOADING ATTACHMENT {file_name} FOR DISPATCH LOAD {dispatch_load_no} ({dispatch_load_id})')
        upload_dispatch_load_attachment(client, dispatch_load_id, file_name)


if __name__ == '__main__':
    main()
