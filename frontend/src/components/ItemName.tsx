import type { ItemInfo } from "../api";
import { itemName, qualityColor } from "../format";

interface Props {
  item: ItemInfo;
  onSelect?: (id: number) => void;
  size?: number;
}

/** Ícone + nome na cor da qualidade. Clicável para abrir o item. */
export function ItemName({ item, onSelect, size = 22 }: Props) {
  const color = qualityColor(item.quality);
  const name = itemName(item);
  const icon = item.icon ? (
    <img className="item-icon" src={item.icon} alt="" width={size} height={size} style={{ borderColor: color }} />
  ) : (
    <span className="item-icon placeholder" style={{ width: size, height: size, borderColor: color, color }}>
      {name.charAt(0)}
    </span>
  );
  const content = (
    <>
      {icon}
      <span className="item-label" style={{ color }} title={name}>
        {name}
      </span>
    </>
  );
  return onSelect ? (
    <button type="button" className="item-name" onClick={() => onSelect(item.item_id)}>
      {content}
    </button>
  ) : (
    <span className="item-name">{content}</span>
  );
}
