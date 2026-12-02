from apify_client import ApifyClientAsync

TOKEN = 'MY-APIFY-TOKEN'


async def main() -> None:
    apify_client = ApifyClientAsync(TOKEN)

    # Search returns the best matches as a single page of at most 100 Actors.
    result = await apify_client.store().search('instagram posts', limit=10)

    for actor in result.items:
        print(f'{actor.username}/{actor.name}')

    # With as many Actors as the applied limit, more Actors may match the query.
    if len(result.items) == result.limit:
        print('The result may be cut off. Narrow the search with a filter.')
