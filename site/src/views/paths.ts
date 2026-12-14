import type { District, PublishedPlace } from '../content/published';
import { getDistricts, getNearby, getPlaces } from '../content/queries';

export interface PlacePageProps {
  place: PublishedPlace;
  district: District;
  nearby: { place: PublishedPlace; distance: number }[];
}

export async function placePaths(): Promise<{ params: { slug: string }; props: PlacePageProps }[]> {
  const places = await getPlaces();
  const districts = new Map((await getDistricts()).map((district) => [district.id, district]));
  const placesById = new Map(places.map((place) => [place.id, place]));
  const nearby = await getNearby();
  return places.map((place) => {
    const district = districts.get(place.district);
    if (!district) throw new Error(`${place.id}: unknown district ${place.district}`);
    const neighbors = (nearby.get(place.id) ?? []).flatMap(({ id, distance }) => {
      const neighbor = placesById.get(id);
      return neighbor ? [{ place: neighbor, distance }] : [];
    });
    return { params: { slug: place.slug }, props: { place, district, nearby: neighbors } };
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
