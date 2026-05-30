#!/usr/bin/env python3
import argparse
import json
import os
from pathlib import Path

DATA_FILE = Path.home() / '.sculpture.json'


def load_data():
    if not DATA_FILE.exists():
        return {'materials': {}, 'works': {}}
    with open(DATA_FILE, 'r', encoding='utf-8') as f:
        return json.load(f)


def save_data(data):
    with open(DATA_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def add_material(args):
    data = load_data()
    name = args.name
    if name in data['materials']:
        print(f'材料 "{name}" 已存在')
        return
    data['materials'][name] = {
        'unit': args.unit,
        'stock': args.stock,
        'price_per_unit': args.price_per_unit
    }
    save_data(data)
    print(f'已添加材料: {name}')
    print(f'  单位: {args.unit}')
    print(f'  库存: {args.stock} {args.unit}')
    print(f'  单价: {args.price_per_unit} 分/{args.unit}')


def use_material(args):
    data = load_data()
    work_id = args.work_id
    material_name = args.material
    amount = args.amount

    if material_name not in data['materials']:
        print(f'材料 "{material_name}" 不存在')
        return

    if amount <= 0:
        print(f'使用数量必须大于0')
        return

    material = data['materials'][material_name]
    if material['stock'] < amount:
        print(f'库存不足: {material_name} 剩余库存 {material["stock"]} {material["unit"]}，无法使用 {amount} {material["unit"]}')
        return

    material['stock'] -= amount

    if work_id not in data['works']:
        data['works'][work_id] = {}

    if material_name not in data['works'][work_id]:
        data['works'][work_id][material_name] = {'amount': 0, 'total_cost': 0}

    work_material = data['works'][work_id][material_name]
    work_material['amount'] += amount
    work_material['total_cost'] = round(work_material['total_cost'] + amount * material['price_per_unit'], 2)

    save_data(data)
    print(f'作品 {work_id} 已使用 {amount} {material["unit"]} {material_name}')


def calculate_cost(args):
    data = load_data()
    work_id = args.work_id

    if work_id not in data['works'] or not data['works'][work_id]:
        print(f'作品 "{work_id}" 没有使用记录')
        return

    total = 0
    print(f'作品 {work_id} 材料成本明细:')
    for material_name, usage in data['works'][work_id].items():
        cost_fen = round(usage['total_cost'], 2)
        cost_yuan = round(cost_fen / 100, 2)
        total = round(total + cost_fen, 2)
        material = data['materials'].get(material_name, {'unit': '?'})
        print(f'  {material_name}: {usage["amount"]} {material["unit"]} = {cost_yuan:.2f} 元')

    print(f'合计: {round(total / 100, 2):.2f} 元')


def low_stock(args):
    data = load_data()
    threshold = args.threshold
    low_materials = []

    for name, info in data['materials'].items():
        if info['stock'] < threshold:
            low_materials.append((name, info))

    if not low_materials:
        print(f'所有材料库存均不低于 {threshold} 单位')
        return

    print(f'库存不足 {threshold} 单位的材料:')
    for name, info in low_materials:
        print(f'  {name}: {info["stock"]} {info["unit"]} (单价: {info["price_per_unit"]} 分/{info["unit"]})')


def restock(args):
    data = load_data()
    name = args.name
    amount = args.amount
    total_cost = args.total_cost

    if amount <= 0:
        print(f'补货数量必须大于0')
        return

    if name not in data['materials']:
        print(f'材料 "{name}" 不存在')
        return

    material = data['materials'][name]
    new_stock = material['stock'] + amount
    new_price = round(total_cost / amount, 2)
    if total_cost % amount != 0:
        print(f'警告: {total_cost} 分不能被 {amount} 整除，单价取整为 {new_price} 分/{material["unit"]}')

    material['stock'] = new_stock
    material['price_per_unit'] = new_price

    save_data(data)
    print(f'已补货: {name}')
    print(f'  新增: +{amount} {material["unit"]}')
    print(f'  新库存: {new_stock} {material["unit"]}')
    print(f'  新单价: {new_price} 分/{material["unit"]}')


def main():
    parser = argparse.ArgumentParser(description='雕塑材料库存和作品成本管理工具')
    subparsers = parser.add_subparsers(dest='command', required=True)

    parser_add = subparsers.add_parser('add-material', help='添加新材料')
    parser_add.add_argument('name', help='材料名称')
    parser_add.add_argument('--unit', required=True, help='单位 (如 kg, m)')
    parser_add.add_argument('--stock', type=float, required=True, help='初始库存数量')
    parser_add.add_argument('--price-per-unit', type=int, required=True, help='单价 (分/单位)')
    parser_add.set_defaults(func=add_material)

    parser_use = subparsers.add_parser('use-material', help='记录作品使用材料')
    parser_use.add_argument('work_id', help='作品ID')
    parser_use.add_argument('material', help='材料名称')
    parser_use.add_argument('--amount', type=float, required=True, help='使用数量')
    parser_use.set_defaults(func=use_material)

    parser_cost = subparsers.add_parser('cost', help='计算作品材料总成本')
    parser_cost.add_argument('work_id', help='作品ID')
    parser_cost.set_defaults(func=calculate_cost)

    parser_low = subparsers.add_parser('low-stock', help='查看库存不足的材料')
    parser_low.add_argument('--threshold', type=float, default=2, help='库存阈值 (默认: 2)')
    parser_low.set_defaults(func=low_stock)

    parser_restock = subparsers.add_parser('restock', help='补货并更新单价')
    parser_restock.add_argument('name', help='材料名称')
    parser_restock.add_argument('--amount', type=float, required=True, help='补货数量')
    parser_restock.add_argument('--total-cost', type=int, required=True, help='本次补货总成本 (分)')
    parser_restock.set_defaults(func=restock)

    args = parser.parse_args()
    args.func(args)


if __name__ == '__main__':
    main()
