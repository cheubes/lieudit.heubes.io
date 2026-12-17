import type { District, PublishedPlace } from '../content/published';
import { getDistricts, getNearby, getPlaces } from '../content/queries';
import { placeTitleNames } from '../lib/place-titles';

export interface PlacePageProps {
  place: PublishedPlace;
  district: District;
  nearby: { place: PublishedPlace; distance: number }[];
  /** The name in the title of the page: with the address when another place has the same name. */
  titleName: string;
}

export async function placePaths(): Promise<{ params: { slug: string }; props: PlacePageProps }[]> {
  const places = await getPlaces();
  const districts = new Map((await getDistricts()).map((district) => [district.id, district]));
  const placesById = new Map(places.map((place) => [place.id, place]));
  const nearby = await getNearby();
  const titleNames = placeTitleNames(
    places.map(({ id, name, address, facts }) => ({
      id,
      name,
      address,
      inscriptions: facts.filter((fact) => fact.kind === 'inscription').map((fact) => fact.text),
    })),
  );
  return places.map((place) => {
    const district = districts.get(place.district);
    if (!district) throw new Error(`${place.id}: unknown district ${place.district}`);
    const neighbors = (nearby.get(place.id) ?? []).flatMap(({ id, distance }) => {
      const neighbor = placesById.get(id);
      return neighbor ? [{ place: neighbor, distance }] : [];
    });
    const titleName = titleNames.get(place.id) ?? place.name;
    return { params: { slug: place.slug }, props: { place, district, nearby: neighbors, titleName } };
  });
}

export interface DistrictPageProps {
  district: District;
  places: PublishedPlace[];
}

export async function districtPaths(): Promise<
  { params: { id: string }; props: DistrictPageProps }[]
> {
  const places = await getPlaces();
  return (await getDistricts()).map((district) => ({
    params: { id: district.id },
    props: { district, places: places.filter((place) => place.district === district.id) },
  }));
}
