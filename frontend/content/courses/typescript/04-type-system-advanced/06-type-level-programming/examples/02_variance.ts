// 변성(variance): 어떤 방향으로 대입할 수 있는가
export {};

type Animal = { name: string };
type Dog = Animal & { breed: string };
type Cat = Animal & { lives: number };

// 공변(covariant): Dog 가 Animal 의 서브타입이면 Producer<Dog> 도 Producer<Animal> 이 됩니다.
type Producer<T> = () => T;
const dogProducer: Producer<Dog> = () => ({ name: "바둑이", breed: "진돗개" });
const animalProducer: Producer<Animal> = dogProducer;
console.log("공변 생산자:", animalProducer().name);

// 반공변(contravariant): Consumer<Animal> 이 Consumer<Dog> 자리에 들어갑니다.
type Consumer<T> = (value: T) => void;
const animalConsumer: Consumer<Animal> = (animal) => console.log("동물:", animal.name);
const dogConsumer: Consumer<Dog> = animalConsumer;
dogConsumer({ name: "바둑이", breed: "진돗개" });

// 반대 방향은 성립하지 않습니다.
const dogOnlyConsumer: Consumer<Dog> = (dog) => console.log("개:", dog.breed);
// @ts-expect-error — Dog 만 받는 함수를 Animal 자리에 넣으면 Cat 이 들어올 수 있습니다
const animalConsumer2: Consumer<Animal> = dogOnlyConsumer;
void animalConsumer2;

// 불변(invariant)이 이상적이지만, TypeScript 는 mutable 프로퍼티도 공변으로 취급합니다.
// 아래 대입은 허용되지만, Animal 을 넣으면 DogBox 에 다른 동물이 섞일 수 있습니다.
type Box<T> = { value: T };
const dogBox: Box<Dog> = { value: { name: "바둑이", breed: "진돗개" } };
const animalBox: Box<Animal> = dogBox;
animalBox.value = { name: "나비" };
console.log("불변 구멍:", dogBox.value.name);

// in/out 애너테이션으로 의도를 표시할 수 있습니다(TypeScript 4.7+).
interface ReadOnlyBox<out T> {
  get(): T;
}
interface WriteOnlyBox<in T> {
  set(value: T): void;
}

const readDog: ReadOnlyBox<Dog> = { get: () => ({ name: "바둑이", breed: "진돗개" }) };
const readAnimal: ReadOnlyBox<Animal> = readDog;
const writeAnimal: WriteOnlyBox<Animal> = { set: (value) => console.log(value.name) };
const writeDog: WriteOnlyBox<Dog> = writeAnimal;
console.log("out/in:", readAnimal.get().name, writeDog);

// 배열은 TypeScript 에서 공변입니다. 읽기에는 안전하지만 쓰기에는 구멍이 있습니다.
const dogs: Dog[] = [{ name: "바둑이", breed: "진돗개" }];
const animals: Animal[] = dogs;
const cat: Cat = { name: "나비", lives: 9 };
// Animal[] 을 통해 Cat 을 넣으면 실제 dogs 배열에 Cat 이 섞입니다. 컴파일러는 막지 못합니다.
animals.push(cat);
console.log("배열 공변:", dogs.length, "마지막:", dogs[1]?.name);

// 메서드 매개변수는 strictFunctionTypes 의 예외로 이변(bivariant)입니다.
type MethodConsumer<T> = { consume(value: T): void };
type PropertyConsumer<T> = { consume: (value: T) => void };

const methodAnimal: MethodConsumer<Animal> = { consume: (value) => console.log(value.name) };
const methodDog: MethodConsumer<Dog> = methodAnimal;   // 안전: Animal 을 받는 함수는 Dog 도 받습니다
const methodDogOnly: MethodConsumer<Dog> = { consume: (dog) => console.log(dog.breed) };
const methodAnimal2: MethodConsumer<Animal> = methodDogOnly;   // 이변이라 허용됩니다
const propertyDogOnly: PropertyConsumer<Dog> = { consume: (dog) => console.log(dog.breed) };
// @ts-expect-error — 함수 프로퍼티는 반공변이라 Dog 전용 함수를 Animal 자리에 넣을 수 없습니다
const propertyAnimal2: PropertyConsumer<Animal> = propertyDogOnly;
void methodDog;
void methodAnimal2;
void propertyAnimal2;

// 실무에서는 입력은 넓게(반공변), 출력은 좁게(공변) 받는 것이 안전합니다.
function mapDog(mapper: (dog: Dog) => Animal): Animal[] {
  return dogs.slice(0, 1).map(mapper);
}
console.log("mapDog:", mapDog((dog) => ({ name: dog.breed })));
